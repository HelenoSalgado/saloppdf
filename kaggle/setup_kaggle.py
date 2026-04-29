import subprocess

def setup():
    print("🚀 SETUP KAGGLE: SIMPLIFICADO")
    # Instala apenas o mineru e o paddle de forma silenciosa
    subprocess.run(["pip", "install", "-q", "mineru[all]", "paddlepaddle-gpu"], check=True)
    print("✅ Setup concluído.")

if __name__ == "__main__":
    setup()
