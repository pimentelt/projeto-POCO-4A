"""@file interface_usuario.py
@brief Interface gráfica exclusiva do Usuário do Sistema Digital do RU (UTFPR).
@details Registra as compras em arquivo JSON ('pedidos_sessao.json'), exibe
         o Nome do Usuário e seu RA / ID / Código Externo, e separa as formas
         de pagamento entre Cartão de Débito e Cartão de Crédito.
"""

import json
import os
import sys
import tkinter as tk
from tkinter import messagebox

RAIZ_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA_BACKEND = os.path.join(RAIZ_PROJETO, "back_end")
for caminho in (RAIZ_PROJETO, PASTA_BACKEND):
    if caminho not in sys.path:
        sys.path.insert(0, caminho)

from back_end.caixa import CaixaRU
from back_end.pedidos import MetodoPagamento, Pedido, criar_cardapio_padrao
from back_end.usuarios import Aluno, Externo, Servidor, Usuario

ARQUIVO_JSON = os.path.join(RAIZ_PROJETO, "pedidos_sessao.json")

OPCOES_PAGAMENTO_TELA = (
    MetodoPagamento.DINHEIRO_ESPECIE.value,
    MetodoPagamento.PIX.value,
    "Cartão de Débito",
    "Cartão de Crédito",
)


class TelaUsuarioRU(tk.Tk):
    """@brief Janela exclusiva de compra e pagamento do Usuário do RU."""

    LARGURA_QUEBRA_MOBILE = 760

    def __init__(self) -> None:
        super().__init__()
        self.title("Sistema Digital do RU — Autoatendimento (Usuário)")

        self.cardapio = criar_cardapio_padrao()
        self.caixa = CaixaRU()
        self.pedido_atual: Pedido | None = None
        self.proximo_id_pedido = self._obter_proximo_id_disponivel()

        self._logo_original: tk.PhotoImage | None = None
        self.imagem_logo: tk.PhotoImage | None = None
        self._fator_logo_atual: int | None = None
        self._modo_layout_atual: str | None = None
        self._ultima_largura: int = 0

        self._configurar_geometria_adaptativa()
        self._criar_container_rolavel()
        self._montar_cabecalho()
        self._montar_area_usuario()
        self._montar_rodape()
        self._preencher_lista_cardapio()

        self.bind("<Configure>", self._ao_redimensionar_janela)

    def _ler_registros_json(self) -> list[dict]:
        """@brief Lê todos os registros do arquivo JSON de compras e retiradas."""
        if not os.path.exists(ARQUIVO_JSON):
            return []
        try:
            with open(ARQUIVO_JSON, mode="r", encoding="utf-8") as arq:
                dados = json.load(arq)
                return dados if isinstance(dados, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _obter_proximo_id_disponivel(self) -> int:
        """@brief Obtém o próximo número sequencial de pedido a partir do JSON."""
        registros = self._ler_registros_json()
        if not registros:
            return 1
        try:
            return max(int(r.get("id_pedido", 0)) for r in registros) + 1
        except ValueError:
            return 1

    def _registrar_compra_json(self, pedido: Pedido, texto_metodo_escolhido: str) -> None:
        """@brief Salva a compra concluída no arquivo JSON compartilhado com o Caixa."""
        registros = self._ler_registros_json()

        nova_entrada = {
            "id_pedido": pedido.id_pedido,
            "perfil": self.perfil_selecionado.get(),
            "nome_usuario": pedido.usuario.nome,
            "email": pedido.usuario.email,
            "ra_id_codigo": pedido.usuario.identificador,
            "codigo_interno": pedido.codigo_retirada,
            "valor_total": pedido.valor_total,
            "metodo_pagamento": texto_metodo_escolhido,
            "status": "aguardando_retirada",
            "itens": [
                {
                    "id_item": item.id_item,
                    "nome": item.nome,
                    "preco": item.preco,
                    "quantidade": qtd,
                    "entregue": False,
                }
                for item, qtd in pedido.itens
            ],
        }

        registros = [r for r in registros if r.get("id_pedido") != pedido.id_pedido]
        registros.append(nova_entrada)

        with open(ARQUIVO_JSON, mode="w", encoding="utf-8") as arq:
            json.dump(registros, arq, ensure_ascii=False, indent=2)

    def _configurar_geometria_adaptativa(self) -> None:
        largura_aparelho = self.winfo_screenwidth()
        altura_aparelho = self.winfo_screenheight()

        largura_inicial = min(1000, max(340, int(largura_aparelho * 0.90)))
        altura_inicial = min(720, max(480, int(altura_aparelho * 0.86)))

        pos_x = max(0, (largura_aparelho - largura_inicial) // 2)
        pos_y = max(0, (altura_aparelho - altura_inicial) // 2)

        self.geometry(f"{largura_inicial}x{altura_inicial}+{pos_x}+{pos_y}")
        self.minsize(330, 460)

    def _criar_container_rolavel(self) -> None:
        self.canvas_principal = tk.Canvas(self, highlightthickness=0)
        self.barra_rolagem = tk.Scrollbar(
            self, orient="vertical", command=self.canvas_principal.yview
        )
        self.canvas_principal.configure(yscrollcommand=self.barra_rolagem.set)

        self.barra_rolagem.pack(side="right", fill="y")
        self.canvas_principal.pack(side="left", fill="both", expand=True)

        self.painel_rolavel = tk.Frame(self.canvas_principal)
        self._id_janela_canvas = self.canvas_principal.create_window(
            (0, 0), window=self.painel_rolavel, anchor="nw"
        )

        self.painel_rolavel.bind(
            "<Configure>",
            lambda _e: self.canvas_principal.configure(
                scrollregion=self.canvas_principal.bbox("all")
            ),
        )
        self.canvas_principal.bind(
            "<Configure>",
            lambda e: self.canvas_principal.itemconfig(
                self._id_janela_canvas, width=e.width
            ),
        )

        self.bind_all("<MouseWheel>", self._rolar_com_mouse)
        self.bind_all("<Button-4>", lambda _e: self.canvas_principal.yview_scroll(-1, "units"))
        self.bind_all("<Button-5>", lambda _e: self.canvas_principal.yview_scroll(1, "units"))

    def _rolar_com_mouse(self, evento: tk.Event) -> None:
        if self.canvas_principal.bbox("all"):
            self.canvas_principal.yview_scroll(int(-1 * (evento.delta / 120)), "units")

    def _montar_cabecalho(self) -> None:
        painel_superior = tk.Frame(self.painel_rolavel, padx=12, pady=10)
        painel_superior.pack(side="top", fill="x")

        pasta_gui = os.path.dirname(os.path.abspath(__file__))
        caminhos_possiveis = [
            os.path.join(pasta_gui, "UTFPR-Logo.png"),
            os.path.join(RAIZ_PROJETO, "UTFPR-Logo.png"),
        ]

        for caminho in caminhos_possiveis:
            if os.path.exists(caminho):
                try:
                    self._logo_original = tk.PhotoImage(file=caminho)
                    break
                except tk.TclError:
                    self._logo_original = None

        self.rotulo_logo = tk.Label(painel_superior)
        self.rotulo_logo.pack(side="top")
        self._atualizar_escala_logo(self.winfo_screenwidth())

        self.rotulo_titulo = tk.Label(
            painel_superior,
            text="Restaurante Universitário — Terminal de Pedidos do Usuário",
            font=("Arial", 12, "bold"),
            justify="center",
            pady=6,
        )
        self.rotulo_titulo.pack(side="top", fill="x")

    def _atualizar_escala_logo(self, largura_disponivel: int) -> None:
        if self._logo_original is None:
            self.rotulo_logo.config(
                text="UTFPR — Universidade Tecnológica Federal do Paraná",
                font=("Arial", 11, "bold"),
            )
            return

        largura_alvo = min(240, max(130, int(largura_disponivel * 0.45)))
        fator_escala = max(1, self._logo_original.width() // largura_alvo)

        if fator_escala != self._fator_logo_atual:
            self._fator_logo_atual = fator_escala
            self.imagem_logo = self._logo_original.subsample(fator_escala, fator_escala)
            self.rotulo_logo.config(image=self.imagem_logo)

    def _montar_area_usuario(self) -> None:
        self.painel_conteudo = tk.Frame(self.painel_rolavel, padx=14, pady=4)
        self.painel_conteudo.pack(expand=True, fill="both")

        # ---------------- BLOCO 1: IDENTIFICAÇÃO E CARDÁPIO ----------------
        self.painel_esquerda = tk.LabelFrame(
            self.painel_conteudo,
            text=" 1. Identificação do Usuário e Cardápio ",
            font=("Arial", 10, "bold"),
            padx=10,
            pady=8,
        )
        self.painel_esquerda.columnconfigure(1, weight=1)

        tk.Label(self.painel_esquerda, text="Perfil:").grid(row=0, column=0, sticky="w", pady=4)
        self.perfil_selecionado = tk.StringVar(value="Aluno")
        self.seletor_perfil = tk.OptionMenu(
            self.painel_esquerda,
            self.perfil_selecionado,
            "Aluno",
            "Servidor",
            "Externo",
            command=self._atualizar_dica_identificador,
        )
        self.seletor_perfil.grid(row=0, column=1, sticky="ew", padx=(6, 0), pady=4)

        tk.Label(self.painel_esquerda, text="Nome Completo:").grid(
            row=1, column=0, sticky="w", pady=4
        )
        self.campo_nome = tk.Entry(self.painel_esquerda, width=14)
        self.campo_nome.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=4)

        tk.Label(self.painel_esquerda, text="E-mail:").grid(row=2, column=0, sticky="w", pady=4)
        self.campo_email = tk.Entry(self.painel_esquerda, width=14)
        self.campo_email.grid(row=2, column=1, sticky="ew", padx=(6, 0), pady=4)

        self.rotulo_identificador = tk.Label(self.painel_esquerda, text="RA (7 dígitos):")
        self.rotulo_identificador.grid(row=3, column=0, sticky="w", pady=4)
        self.campo_identificador = tk.Entry(self.painel_esquerda, width=14)
        self.campo_identificador.grid(row=3, column=1, sticky="ew", padx=(6, 0), pady=4)

        tk.Label(
            self.painel_esquerda,
            text="Itens Disponíveis no Cardápio:",
            font=("Arial", 9, "bold"),
        ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 4))

        self.lista_cardapio = tk.Listbox(self.painel_esquerda, height=9, width=20)
        self.lista_cardapio.grid(row=5, column=0, columnspan=2, sticky="nsew", pady=4)

        painel_qtd = tk.Frame(self.painel_esquerda)
        painel_qtd.grid(row=6, column=0, columnspan=2, sticky="ew", pady=8)

        tk.Label(painel_qtd, text="Qtd:").pack(side="left")
        self.campo_quantidade = tk.Entry(painel_qtd, width=5)
        self.campo_quantidade.insert(0, "1")
        self.campo_quantidade.pack(side="left", padx=6)

        self.botao_adicionar = tk.Button(
            painel_qtd,
            text="Adicionar ao Pedido",
            bg="#FFCC00",
            fg="#111111",
            font=("Arial", 9, "bold"),
            command=self.adicionar_item_ao_pedido,
        )
        self.botao_adicionar.pack(side="right", fill="x", expand=True)

        # ---------------- BLOCO 2: RESUMO E PAGAMENTO ----------------
        self.painel_direita = tk.LabelFrame(
            self.painel_conteudo,
            text=" 2. Resumo da Compra e Pagamento ",
            font=("Arial", 10, "bold"),
            padx=10,
            pady=8,
        )

        self.rotulo_usuario_ativo = tk.Label(
            self.painel_direita, text="Usuário: Nenhum pedido iniciado", anchor="w", justify="left"
        )
        self.rotulo_usuario_ativo.pack(fill="x", pady=2)

        self.rotulo_status_pedido = tk.Label(
            self.painel_direita,
            text="Status: Aguardando itens",
            font=("Arial", 9, "bold"),
            fg="#444444",
            anchor="w",
            justify="left",
        )
        self.rotulo_status_pedido.pack(fill="x", pady=2)

        self.lista_itens_pedido = tk.Listbox(self.painel_direita, height=8, width=20)
        self.lista_itens_pedido.pack(fill="both", expand=True, pady=6)

        self.rotulo_valor_total = tk.Label(
            self.painel_direita,
            text="Total do Pedido: R$ 0,00",
            font=("Arial", 11, "bold"),
            anchor="e",
        )
        self.rotulo_valor_total.pack(fill="x", pady=4)

        quadro_pagamento = tk.LabelFrame(self.painel_direita, text=" Pagamento ", padx=8, pady=8)
        quadro_pagamento.pack(fill="x", pady=6)
        quadro_pagamento.columnconfigure(1, weight=1)

        tk.Label(quadro_pagamento, text="Forma:").grid(row=0, column=0, sticky="w", pady=4)
        self.metodo_selecionado = tk.StringVar(value=MetodoPagamento.DINHEIRO_ESPECIE.value)
        self.seletor_pagamento = tk.OptionMenu(
            quadro_pagamento,
            self.metodo_selecionado,
            *OPCOES_PAGAMENTO_TELA,
            command=self._ao_trocar_forma_pagamento,
        )
        self.seletor_pagamento.grid(row=0, column=1, sticky="ew", padx=(6, 0), pady=4)

        tk.Label(quadro_pagamento, text="Valor Recebido (R$):").grid(
            row=1, column=0, sticky="w", pady=4
        )
        self.campo_valor_pago = tk.Entry(quadro_pagamento, width=12)
        self.campo_valor_pago.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=4)
        self.campo_valor_pago.bind("<Return>", lambda _e: self.processar_pagamento())

        self.botao_pagar = tk.Button(
            quadro_pagamento,
            text="Confirmar Pagamento",
            bg="#2E7D32",
            fg="#FFFFFF",
            font=("Arial", 9, "bold"),
            pady=5,
            command=self.processar_pagamento,
        )
        self.botao_pagar.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 2))

    def _montar_rodape(self) -> None:
        painel_inferior = tk.Frame(self.painel_rolavel, padx=14, pady=10)
        painel_inferior.pack(side="bottom", fill="x")
        painel_inferior.columnconfigure(0, weight=1)

        self.rotulo_mensagem_sistema = tk.Label(
            painel_inferior,
            text="Preencha seus dados e selecione um item do cardápio para iniciar.",
            fg="#333333",
            anchor="w",
            justify="left",
        )
        self.rotulo_mensagem_sistema.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.botao_novo_atendimento = tk.Button(
            painel_inferior,
            text="Nova Compra",
            command=self.reiniciar_atendimento,
        )
        self.botao_novo_atendimento.grid(row=0, column=1, sticky="e")

    def _ao_redimensionar_janela(self, evento: tk.Event) -> None:
        if evento.widget is not self:
            return

        largura_atual = evento.width
        if largura_atual == self._ultima_largura:
            return
        self._ultima_largura = largura_atual

        self._atualizar_escala_logo(largura_atual)
        self.rotulo_titulo.config(wraplength=max(260, largura_atual - 40))
        self.rotulo_mensagem_sistema.config(wraplength=max(180, largura_atual - 180))

        largura_bloco = (
            largura_atual - 50
            if largura_atual < self.LARGURA_QUEBRA_MOBILE
            else (largura_atual // 2) - 50
        )
        self.rotulo_usuario_ativo.config(wraplength=max(220, largura_bloco))
        self.rotulo_status_pedido.config(wraplength=max(220, largura_bloco))

        novo_modo = (
            "coluna_unica"
            if largura_atual < self.LARGURA_QUEBRA_MOBILE
            else "duas_colunas"
        )

        if novo_modo != self._modo_layout_atual:
            self._modo_layout_atual = novo_modo
            if novo_modo == "coluna_unica":
                self.painel_conteudo.columnconfigure(0, weight=1, uniform="")
                self.painel_conteudo.columnconfigure(1, weight=0, uniform="")
                self.painel_esquerda.grid(row=0, column=0, sticky="nsew", padx=0, pady=(0, 10))
                self.painel_direita.grid(row=1, column=0, sticky="nsew", padx=0, pady=(0, 6))
            else:
                self.painel_conteudo.columnconfigure(0, weight=1, uniform="colunas")
                self.painel_conteudo.columnconfigure(1, weight=1, uniform="colunas")
                self.painel_esquerda.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=0)
                self.painel_direita.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=0)

    def _preencher_lista_cardapio(self) -> None:
        self.lista_cardapio.delete(0, tk.END)
        for item in self.cardapio.itens:
            self.lista_cardapio.insert(
                tk.END, f"[{item.id_item:02d}] {item.nome} — R$ {item.preco:.2f}"
            )

    def _atualizar_dica_identificador(self, perfil: str) -> None:
        if perfil == "Aluno":
            self.rotulo_identificador.config(text="RA (7 dígitos):")
        elif perfil == "Servidor":
            self.rotulo_identificador.config(text="ID Servidor (8 dígitos):")
        else:
            self.rotulo_identificador.config(text="Código Externo:")

    def _rotulo_identificador_limpo(self) -> str:
        perfil = self.perfil_selecionado.get()
        if perfil == "Aluno":
            return "RA"
        if perfil == "Servidor":
            return "ID Servidor"
        return "Código Externo"

    def _ao_trocar_forma_pagamento(self, _metodo: str) -> None:
        if self.pedido_atual is not None and self.pedido_atual.status == "aguardando_pagamento":
            self._preencher_valor_a_pagar()

    def _preencher_valor_a_pagar(self) -> None:
        if self.pedido_atual is None:
            return
        self.campo_valor_pago.delete(0, tk.END)
        self.campo_valor_pago.insert(0, f"{self.pedido_atual.valor_total:.2f}")

    def _criar_usuario_selecionado(self) -> Usuario:
        perfil = self.perfil_selecionado.get()
        nome = self.campo_nome.get()
        email = self.campo_email.get()
        identificador = self.campo_identificador.get()

        if perfil == "Aluno":
            return Aluno(nome, email, identificador)
        if perfil == "Servidor":
            return Servidor(nome, email, identificador)
        return Externo(nome, email, identificador)

    def adicionar_item_ao_pedido(self) -> None:
        selecao = self.lista_cardapio.curselection()
        if not selecao:
            self.mostrar_erro("Selecione um item do cardápio antes de adicionar.")
            return

        try:
            quantidade = int(self.campo_quantidade.get().strip())
        except ValueError:
            self.mostrar_erro("A quantidade deve ser um número inteiro válido.")
            return

        try:
            if self.pedido_atual is None:
                usuario = self._criar_usuario_selecionado()
                self.proximo_id_pedido = self._obter_proximo_id_disponivel()
                self.pedido_atual = Pedido(self.proximo_id_pedido, usuario)
                self.proximo_id_pedido += 1
                self._alternar_campos_usuario(habilitado=False)

            indice_selecionado = selecao[0]
            item_escolhido = self.cardapio.itens[indice_selecionado]
            self.pedido_atual.adicionar_item(item_escolhido, quantidade)

            self._atualizar_resumo_pedido()
            self._preencher_valor_a_pagar()
            tipo_id = self._rotulo_identificador_limpo()
            self.rotulo_mensagem_sistema.config(
                text=f"Item '{item_escolhido.nome}' (x{quantidade}) adicionado para "
                     f"{self.pedido_atual.usuario.nome} ({tipo_id}: {self.pedido_atual.usuario.identificador}).",
                fg="#006600",
            )
        except ValueError as erro:
            self.mostrar_erro(str(erro))

    def _obter_enum_pagamento(self, texto_metodo: str) -> MetodoPagamento:
        """@brief Mapeia Débito e Crédito para MetodoPagamento.CARTAO no back_end."""
        if texto_metodo in ("Cartão de Débito", "Cartão de Crédito"):
            return MetodoPagamento.CARTAO
        for metodo in MetodoPagamento:
            if metodo.value == texto_metodo:
                return metodo
        raise ValueError(f"Forma de pagamento inválida: {texto_metodo}")

    def processar_pagamento(self) -> None:
        if self.pedido_atual is None:
            self.mostrar_erro("Inicie um pedido adicionando itens antes de pagar.")
            return

        texto_valor = self.campo_valor_pago.get().strip().replace(",", ".")
        try:
            valor_recebido = float(texto_valor)
        except ValueError:
            self.mostrar_erro("Informe um valor numérico válido no campo 'Valor Recebido (R$)'.")
            return

        try:
            texto_metodo = self.metodo_selecionado.get()
            metodo_enum = self._obter_enum_pagamento(texto_metodo)
            troco = self.caixa.registrar_pagamento_pedido(
                self.pedido_atual, metodo_enum, valor_recebido
            )

            self._registrar_compra_json(self.pedido_atual, texto_metodo)
            self._atualizar_resumo_pedido()

            tipo_id = self._rotulo_identificador_limpo()
            nome_usr = self.pedido_atual.usuario.nome
            ident_usr = self.pedido_atual.usuario.identificador

            codigos_itens = ", ".join(
                f"{item.nome} (x{qtd})"
                for item, qtd in self.pedido_atual.itens
            )

            detalhe_troco = (
                f"\nTroco: R$ {troco:.2f}"
                if metodo_enum == MetodoPagamento.DINHEIRO_ESPECIE
                else ""
            )

            messagebox.showinfo(
                "Pagamento Confirmado — RU UTFPR",
                f"Pagamento via {texto_metodo} confirmado!{detalhe_troco}\n\n"
                f"Usuário: {nome_usr}\n"
                f"{tipo_id}: {ident_usr}\n"
                f"Produtos Comprados: {codigos_itens}\n\n"
                f"Dirija-se ao balcão e informe seu {tipo_id} ({ident_usr}) para retirar.",
            )
            self.rotulo_mensagem_sistema.config(
                text=f"Compra salva ({texto_metodo})! Usuário: {nome_usr} | {tipo_id}: {ident_usr} — pronto para retirada.",
                fg="#006600",
            )
        except ValueError as erro:
            self.mostrar_erro(str(erro))

    def _atualizar_resumo_pedido(self) -> None:
        if self.pedido_atual is None:
            return

        usuario = self.pedido_atual.usuario
        tipo_id = self._rotulo_identificador_limpo()

        self.rotulo_usuario_ativo.config(
            text=f"Usuário: {usuario.nome} | {tipo_id}: {usuario.identificador}"
        )
        self.rotulo_status_pedido.config(
            text=f"Status: {self.pedido_atual.status.replace('_', ' ').upper()}"
        )

        self.lista_itens_pedido.delete(0, tk.END)
        for item, qtd in self.pedido_atual.itens:
            subtotal = item.preco * qtd
            self.lista_itens_pedido.insert(
                tk.END,
                f"{usuario.nome} ({tipo_id}: {usuario.identificador}) — {qtd}x {item.nome} — R$ {subtotal:.2f}",
            )

        self.rotulo_valor_total.config(
            text=f"Total do Pedido: R$ {self.pedido_atual.valor_total:.2f}"
        )

    def _alternar_campos_usuario(self, habilitado: bool) -> None:
        estado = "normal" if habilitado else "disabled"
        self.campo_nome.config(state=estado)
        self.campo_email.config(state=estado)
        self.campo_identificador.config(state=estado)
        self.seletor_perfil.config(state=estado)

    def reiniciar_atendimento(self) -> None:
        self.pedido_atual = None
        self._alternar_campos_usuario(habilitado=True)

        self.campo_nome.delete(0, tk.END)
        self.campo_email.delete(0, tk.END)
        self.campo_identificador.delete(0, tk.END)
        self.campo_valor_pago.delete(0, tk.END)
        self.campo_quantidade.delete(0, tk.END)
        self.campo_quantidade.insert(0, "1")

        self.lista_itens_pedido.delete(0, tk.END)
        self.rotulo_usuario_ativo.config(text="Usuário: Nenhum pedido iniciado")
        self.rotulo_status_pedido.config(text="Status: Aguardando itens")
        self.rotulo_valor_total.config(text="Total do Pedido: R$ 0,00")
        self.rotulo_mensagem_sistema.config(
            text="Pronto para nova compra.", fg="#333333"
        )
        self.campo_nome.focus()

    def mostrar_erro(self, mensagem: str) -> None:
        self.rotulo_mensagem_sistema.config(text=mensagem, fg="#CC0000")
        messagebox.showerror("Atenção — Sistema RU UTFPR", mensagem)


if __name__ == "__main__":
    TelaUsuarioRU().mainloop()