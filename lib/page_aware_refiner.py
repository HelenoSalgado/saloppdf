from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from core.globals.regex_catalog import RegexCatalog
from lib.footnote_extractor import FootnoteExtractor
from lib.heading_organizer import HeadingOrganizer
from lib.latex_converter import LatexConverter
from lib.quote_converter import QuoteConverter
from lib.text_normalizer import TextNormalizer

_PAGE_MARKER_FMT = "<!-- page: {page} -->"
_PAGE_MARKER_RE = re.compile(r"^\s*<!--\s*page:\s*(\d+)\s*-->\s*$", re.MULTILINE)
_FOOTNOTE_REF_RE = re.compile(r"\[\^(\d+)\]")
_FOOTNOTE_DEF_RE = re.compile(r"^\[\^(\d+)\]:\s*(.*)$")


@dataclass(frozen=True)
class RefinedPage:
    """Página individual refinada em Markdown limpo com trilha de cabeçalhos."""

    page: int
    text: str
    heading_path: str = ""


@dataclass(frozen=True)
class RefinedChunk:
    """Chunk estruturado por seção/parágrafos mantendo página inicial e final."""

    chunk_index: int
    page_start: int
    page_end: int
    heading_path: str
    text: str
    footnote_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class RefinedDocument:
    """Documento consolidado pronto para indexação híbrida no `ia.irse.com.br`."""

    contenthash: str
    title: str
    markdown: str
    footnotes: dict[str, str]
    pages: tuple[RefinedPage, ...]
    chunks: tuple[RefinedChunk, ...]
    page_count: int
    pipeline_version: str = "saloppdf-v2.1"

    def to_dict(self) -> dict[str, object]:
        return {
            "contenthash": self.contenthash,
            "title": self.title,
            "pipeline_version": self.pipeline_version,
            "page_count": self.page_count,
            "markdown": self.markdown,
            "footnotes": dict(self.footnotes),
            "pages": [
                {"page": p.page, "text": p.text, "heading_path": p.heading_path}
                for p in self.pages
            ],
            "chunks": [
                {
                    "chunk_index": c.chunk_index,
                    "page_start": c.page_start,
                    "page_end": c.page_end,
                    "heading_path": c.heading_path,
                    "text": c.text,
                    "footnote_refs": list(c.footnote_refs),
                }
                for c in self.chunks
            ],
        }


@dataclass
class _HeadingTracker:
    levels: dict[int, str] = field(default_factory=dict)

    def update(self, heading_line: str) -> None:
        stripped = heading_line.strip()
        m = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if not m:
            return
        lvl = len(m.group(1))
        title = m.group(2).strip()
        self.levels[lvl] = title
        for k in list(self.levels.keys()):
            if k > lvl:
                del self.levels[k]

    def path(self) -> str:
        return " > ".join(self.levels[k] for k in sorted(self.levels.keys()))


class PageAwareMarkdownRefiner:
    """
    Refinador page-aware que une a reconstrução por página (`*_middle.json` do MinerU
    ou páginas PyMuPDF) a toda a pilha madura do `saloppdf` preservando `<!-- page: N -->`.
    """

    def __init__(self, pipeline_version: str = "saloppdf-v2.1") -> None:
        self.pipeline_version = pipeline_version
        self.latex_converter = LatexConverter()
        self.normalizer = TextNormalizer()
        self.fn_extractor = FootnoteExtractor()
        self.quote_converter = QuoteConverter()
        self.heading_organizer = HeadingOrganizer()

    @staticmethod
    def _extract_block_text(block: dict[str, object]) -> str:
        lines = block.get("lines")
        if not isinstance(lines, list):
            return ""
        parts: list[str] = []
        for line in lines:
            if not isinstance(line, dict):
                continue
            spans = line.get("spans")
            if not isinstance(spans, list):
                continue
            line_text = "".join(
                str(sp.get("content") or "") for sp in spans if isinstance(sp, dict)
            ).strip()
            if line_text:
                parts.append(line_text)
        joined = ""
        for piece in parts:
            if not joined:
                joined = piece
            elif joined.endswith("-") and piece and piece[0].islower():
                joined = joined[:-1] + piece
            else:
                joined = f"{joined} {piece}"
        return joined.strip()

    @staticmethod
    def _clean_zombie_tables(text: str) -> str:
        lines = text.split("\n")
        cleaned_lines: list[str] = []
        in_table = False
        table_buffer: list[str] = []

        def process_table(buffer: list[str]) -> list[str]:
            rows = [r.strip() for r in buffer if "|" in r]
            if not rows:
                return buffer
            total_cells = 0
            empty_cells = 0
            for row in rows:
                cells = [c.strip() for c in row.split("|") if c.strip()]
                total_cells += len(cells)
                if len(cells) <= 1:
                    empty_cells += 1
            if total_cells < 3 or (len(rows) > 3 and empty_cells / len(rows) > 0.6):
                simplified: list[str] = []
                for row in rows:
                    content = " ".join(
                        c.strip()
                        for c in row.split("|")
                        if c.strip() and not re.match(r"^[- :]+$", c.strip())
                    )
                    if content:
                        simplified.append(f"• {content}")
                return simplified
            return buffer

        for line in lines:
            if "|" in line and not re.match(r"^[ \t]*[>#*\-]", line):
                in_table = True
                table_buffer.append(line)
            else:
                if in_table:
                    cleaned_lines.extend(process_table(table_buffer))
                    table_buffer = []
                    in_table = False
                cleaned_lines.append(line)
        if table_buffer:
            cleaned_lines.extend(process_table(table_buffer))
        return "\n".join(cleaned_lines)

    def _fix_spaced_headings(self, text: str) -> str:
        """Reconstrói títulos com letras espaçadas antes que o normalizador colapse espaços duplos."""
        fixed_lines: list[str] = []
        for line in text.split("\n"):
            stripped = line.lstrip()
            if stripped.startswith("#"):
                m = re.match(r"^(#{1,6}\s+)(.+)$", stripped)
                if m:
                    prefix, heading_body = m.group(1), m.group(2)
                    fixed_lines.append(f"{prefix}{self.heading_organizer.fix_spaced_letters(heading_body)}")
                    continue
            fixed_lines.append(line)
        return "\n".join(fixed_lines)

    @staticmethod
    def _join_broken_paragraphs(text: str) -> str:
        text = RegexCatalog.DEHYPHENATION.sub(r"\1\2", text)
        text = RegexCatalog.PARAGRAPH_JOIN.sub(r"\1 \2", text)
        text = RegexCatalog.COLON_DIALOG_JOIN.sub(r"\1 \2", text)
        text = RegexCatalog.VERTICAL_WHITESPACE.sub("\n\n", text)
        text = RegexCatalog.PARAGRAPH_BREAK_PUNCT.sub(r"\1\n\n", text)
        # Colapsa espaços extras apenas no corpo (preserva múltiplos espaços em títulos com tracking)
        lines = [
            line if line.lstrip().startswith("#") else RegexCatalog.MULTI_SPACES.sub(" ", line)
            for line in text.split("\n")
        ]
        return "\n".join(lines).strip()

    @staticmethod
    def _is_continuation(prev_text: str, curr_text: str) -> bool:
        prev = prev_text.rstrip()
        if not prev or not curr_text:
            return False
        if prev.endswith("-"):
            return True
        if prev[-1] in (",", ":", ";", "(", "—", "–"):
            return True
        if not re.search(r"[.?!:»”\"'\)]$", prev) and curr_text[0].islower():
            return True
        return False

    def _reconstruct_from_middle(
        self,
        middle_json_path: Path,
        content_list_path: Path | None = None,
    ) -> tuple[str, list[str]]:
        data = json.loads(middle_json_path.read_text(encoding="utf-8"))
        pages = data.get("pdf_info") if isinstance(data, dict) else None
        if not isinstance(pages, list):
            return "", []

        chunks: list[str] = []
        raw_notes: list[str] = []
        seen_notes: set[str] = set()

        def add_raw_note(raw: str) -> None:
            cleaned = self.latex_converter.convert(raw.strip())
            if cleaned and cleaned not in seen_notes:
                seen_notes.add(cleaned)
                raw_notes.append(cleaned)

        for p_idx, page_obj in enumerate(pages):
            if not isinstance(page_obj, dict):
                continue
            page_num = int(page_obj.get("page_idx", p_idx)) + 1
            chunks.append(f"\n\n{_PAGE_MARKER_FMT.format(page=page_num)}\n\n")

            discarded = page_obj.get("discarded_blocks")
            if isinstance(discarded, list):
                for d_blk in discarded:
                    if isinstance(d_blk, dict):
                        txt = self._extract_block_text(d_blk)
                        if txt:
                            add_raw_note(txt)

            para_blocks = page_obj.get("para_blocks")
            if not isinstance(para_blocks, list):
                continue

            for blk in para_blocks:
                if not isinstance(blk, dict):
                    continue
                b_type = str(blk.get("type") or "text")
                content = self._extract_block_text(blk)
                if not content:
                    continue

                if b_type == "title":
                    chunks.append(f"\n\n# {content}\n\n")
                elif b_type == "list":
                    chunks.append(f"\n* {content}\n")
                else:
                    # Verifica continuidade através da quebra de bloco/página (ignorando títulos)
                    prev_text = ""
                    prev_idx = -1
                    for idx in range(len(chunks) - 1, -1, -1):
                        cand = chunks[idx].strip()
                        if not cand or _PAGE_MARKER_RE.match(cand):
                            continue
                        prev_text = chunks[idx]
                        prev_idx = idx
                        break
                    prev_stripped = prev_text.strip()
                    is_prev_heading = prev_stripped.startswith("#")
                    if (
                        prev_text
                        and not is_prev_heading
                        and self._is_continuation(prev_text, content)
                    ):
                        prev_clean = prev_text.rstrip()
                        if prev_clean.endswith("-") and content and content[0].islower():
                            # Junta apenas o sufixo da palavra hifenizada antes do marcador de página
                            first_tok, *rest_tok = content.split(" ", 1)
                            chunks[prev_idx] = prev_clean[:-1] + first_tok
                            if rest_tok:
                                chunks.append(f"\n\n{rest_tok[0]}\n\n")
                        else:
                            chunks.append(f" {content}")
                    else:
                        chunks.append(f"\n\n{content}\n\n")

        if content_list_path is not None and content_list_path.exists():
            try:
                cl_data = json.loads(content_list_path.read_text(encoding="utf-8"))
                if isinstance(cl_data, list):
                    for item in cl_data:
                        if isinstance(item, dict) and item.get("type") == "discarded":
                            add_raw_note(str(item.get("text") or ""))
            except (OSError, json.JSONDecodeError):
                pass

        return "".join(chunks), raw_notes

    def _refine_markdown_body(
        self, raw_markdown: str, raw_notes_blocks: Sequence[str]
    ) -> tuple[str, dict[str, str]]:
        # Protege marcadores <!-- page: N --> como parágrafos imutáveis
        markers: dict[str, str] = {}

        def stash_marker(m: re.Match[str]) -> str:
            page_num = m.group(1)
            token = f"@@SALOPPAGE_{page_num}@@"
            markers[token] = _PAGE_MARKER_FMT.format(page=page_num)
            return f"\n\n{token}\n\n"

        text = _PAGE_MARKER_RE.sub(stash_marker, raw_markdown)
        text = self._fix_spaced_headings(text)
        text = self.latex_converter.convert(text)
        text = self.normalizer.normalize(text)
        text = self._clean_zombie_tables(text)
        text = self._join_broken_paragraphs(text)

        text, footnotes = self.fn_extractor.process(text, list(raw_notes_blocks))
        text = self.quote_converter.convert(text)
        text = self.heading_organizer.process(text)

        for token, original in markers.items():
            text = text.replace(token, f"\n\n{original}\n\n")

        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        return text, footnotes

    @staticmethod
    def _split_pages_and_chunk(
        body_markdown: str,
        *,
        max_chunk_chars: int = 1300,
        overlap_chars: int = 120,
    ) -> tuple[list[RefinedPage], list[RefinedChunk]]:
        parts = re.split(r"(<!--\s*page:\s*\d+\s*-->)", body_markdown)
        current_page = 1
        page_buffers: dict[int, list[str]] = {}
        seen_marker = False

        for part in parts:
            m = _PAGE_MARKER_RE.match(part.strip())
            if m:
                current_page = int(m.group(1))
                page_buffers.setdefault(current_page, [])
                seen_marker = True
            else:
                cleaned = part.strip()
                if cleaned:
                    page_buffers.setdefault(current_page if seen_marker else 1, []).append(cleaned)

        tracker = _HeadingTracker()
        refined_pages: list[RefinedPage] = []
        paragraphs_with_page: list[tuple[int, str, str]] = []

        for page_num in sorted(page_buffers.keys()):
            page_text = "\n\n".join(page_buffers[page_num]).strip()
            if not page_text:
                continue
            page_heading = tracker.path()
            for line in page_text.splitlines():
                if line.lstrip().startswith("#"):
                    tracker.update(line)
            if not page_heading:
                page_heading = tracker.path()
            refined_pages.append(
                RefinedPage(page=page_num, text=page_text, heading_path=page_heading)
            )

        # Reconstroi parágrafos mantendo tracker preciso para chunking semântico
        chunk_tracker = _HeadingTracker()
        for page_obj in refined_pages:
            for para in page_obj.text.split("\n\n"):
                p_strip = para.strip()
                if not p_strip:
                    continue
                if p_strip.startswith("#"):
                    chunk_tracker.update(p_strip.splitlines()[0])
                paragraphs_with_page.append((page_obj.page, chunk_tracker.path(), p_strip))

        chunks: list[RefinedChunk] = []
        cur_paras: list[str] = []
        cur_p_start = 0
        cur_p_end = 0
        cur_heading = ""
        cur_len = 0

        def flush_chunk() -> None:
            if not cur_paras:
                return
            joined = "\n\n".join(cur_paras).strip()
            refs = tuple(dict.fromkeys(_FOOTNOTE_REF_RE.findall(joined)))
            chunks.append(
                RefinedChunk(
                    chunk_index=len(chunks),
                    page_start=cur_p_start,
                    page_end=cur_p_end,
                    heading_path=cur_heading,
                    text=joined,
                    footnote_refs=refs,
                )
            )

        for p_num, h_path, p_text in paragraphs_with_page:
            is_heading = p_text.startswith("#")
            would_exceed = cur_len + len(p_text) + 2 > max_chunk_chars
            heading_changed = bool(cur_paras and is_heading and cur_len >= max_chunk_chars // 3)
            if cur_paras and (would_exceed or heading_changed):
                flush_chunk()
                tail = cur_paras[-1] if not cur_paras[-1].startswith("#") else ""
                if tail and len(tail) <= overlap_chars * 2 and not is_heading:
                    cur_paras = [tail]
                    cur_len = len(tail)
                    cur_p_start = cur_p_end
                else:
                    cur_paras = []
                    cur_len = 0
                    cur_p_start = p_num
                cur_heading = h_path
            if not cur_paras:
                cur_p_start = p_num
                cur_heading = h_path
            cur_paras.append(p_text)
            cur_p_end = p_num
            cur_len += len(p_text) + 2

        flush_chunk()
        return refined_pages, chunks

    def refine_mineru_dir(
        self,
        title: str,
        mineru_auto_dir: Path,
        *,
        contenthash: str = "",
    ) -> RefinedDocument:
        """Refina saída do MinerU preservando marcações de página e notas de rodapé."""
        middle_files = sorted(mineru_auto_dir.glob("*_middle.json"))
        cl_files = sorted(mineru_auto_dir.glob("*_content_list.json"))
        md_files = sorted(mineru_auto_dir.glob("*.md"))

        raw_notes_blocks: list[str] = []
        raw_md = ""
        if middle_files:
            raw_md, raw_notes_blocks = self._reconstruct_from_middle(
                middle_files[0],
                cl_files[0] if cl_files else None,
            )
        elif md_files:
            raw_md = f"{_PAGE_MARKER_FMT.format(page=1)}\n\n" + md_files[0].read_text(
                encoding="utf-8"
            )
            if cl_files:
                try:
                    for item in json.loads(cl_files[0].read_text(encoding="utf-8")):
                        if isinstance(item, dict) and item.get("type") == "discarded":
                            cleaned = self.latex_converter.convert(str(item.get("text") or ""))
                            if cleaned:
                                raw_notes_blocks.append(cleaned)
                except (OSError, json.JSONDecodeError):
                    pass

        body_md, footnotes = self._refine_markdown_body(raw_md, raw_notes_blocks)
        pages, chunks = self._split_pages_and_chunk(body_md)

        final_md = body_md
        if footnotes:
            notes_lines = [
                f"[^{num}]: {footnotes[num]}"
                for num in sorted(footnotes.keys(), key=lambda k: int(k) if k.isdigit() else 999)
                if f"[^{num}]" in body_md
            ]
            if notes_lines:
                final_md = f"{body_md}\n\n---\n\n" + "\n\n".join(notes_lines)

        page_count = max((p.page for p in pages), default=0)
        return RefinedDocument(
            contenthash=contenthash,
            title=title,
            markdown=final_md,
            footnotes=footnotes,
            pages=tuple(pages),
            chunks=tuple(chunks),
            page_count=page_count,
            pipeline_version=self.pipeline_version,
        )

    def refine_from_pages(
        self,
        raw_pages: Sequence[tuple[int, str]],
        *,
        title: str,
        contenthash: str = "",
    ) -> RefinedDocument:
        """Refina páginas extraídas (ex.: PyMuPDF) mantendo `<!-- page: N -->` e chunking."""
        blocks: list[str] = []
        for page_num, text in raw_pages:
            clean = text.strip()
            if not clean:
                continue
            blocks.append(f"\n\n{_PAGE_MARKER_FMT.format(page=page_num)}\n\n{clean}")

        raw_md = "".join(blocks)
        body_md, footnotes = self._refine_markdown_body(raw_md, ())
        pages, chunks = self._split_pages_and_chunk(body_md)
        page_count = max((p.page for p in pages), default=len(raw_pages))

        return RefinedDocument(
            contenthash=contenthash,
            title=title,
            markdown=body_md,
            footnotes=footnotes,
            pages=tuple(pages),
            chunks=tuple(chunks),
            page_count=page_count,
            pipeline_version=self.pipeline_version,
        )
