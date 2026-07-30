# coding=utf-8
"""
sitecustomize.py - Hook de inicialização automática do Python no ambiente Salop PDF.
Garante compatibilidade com modelos legado do OpenDataLab / MinerU no PyTorch 2.6+ (weights_only=True).
"""
import sys
import functools

try:
    import torch

    # 1. Tenta adicionar as classes do doclayout_yolo e MinerU à lista de globais seguras (safe_globals) do PyTorch
    try:
        import doclayout_yolo.nn.tasks
        torch.serialization.add_safe_globals([doclayout_yolo.nn.tasks.YOLOv10DetectionModel])
    except Exception:
        pass

    # 2. Patch de fallback no torch.load para compatibilidade de checkpoints externos de IA (PyTorch < 2.6)
    # Se o carregamento com weights_only=True falhar com erro de unpickle de pesos (muito comum em modelos YOLO/MinerU),
    # retenta automaticamente permitindo o carregamento do modelo acadêmico.
    _original_torch_load = torch.load

    @functools.wraps(_original_torch_load)
    def _patched_torch_load(*args, **kwargs):
        try:
            return _original_torch_load(*args, **kwargs)
        except Exception as e:
            error_str = str(e)
            if "WeightsUnpickler error" in error_str or "Unsupported global" in error_str or "weights_only" in error_str:
                # Se falhou devido a weights_only=True do PyTorch 2.6+, tenta com False
                kwargs["weights_only"] = False
                return _original_torch_load(*args, **kwargs)
            raise

    torch.load = _patched_torch_load

except Exception:
    pass
