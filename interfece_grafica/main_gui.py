"""@file main_gui.py
@brief Ponto de entrada da Interface Gráfica (GUI) do sistema do RU.
@details Inicia simultaneamente a janela do Usuário (compra) e a
        janela exclusiva do Caixa RU (validação e entrega) posicionadas lado a lado.
"""

import subprocess
import sys
import os


def main() -> None:
    """@brief Abre as duas interfaces gráficas independentes (Usuário e Caixa RU)."""
    pasta_gui = os.path.dirname(os.path.abspath(__file__))
    caminho_usuario = os.path.join(pasta_gui, "interface_usuario.py")
    caminho_caixa = os.path.join(pasta_gui, "interface_caixa.py")

    processo_usuario = subprocess.Popen([sys.executable, caminho_usuario])
    processo_caixa = subprocess.Popen([sys.executable, caminho_caixa])

    processo_usuario.wait()
    processo_caixa.wait()


if __name__ == "__main__":
    main()