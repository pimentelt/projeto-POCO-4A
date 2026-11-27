"""@file interface_ru.py
@brief Interface gráfica responsiva do Sistema Digital do Restaurante Universitário (UTFPR).
@details Separa a visão de compra do usuário da visão operacional exclusiva do CaixaRU,
         permitindo leitura do código da compra vinculado ao RA/ID/Código Externo,
         conferência dos itens e seleção para entrega.
"""

import os
import sys
import tkinter as tk
from tkinter import messagebox, ttk

RAIZ_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA_BACKEND = os.path.join(RAIZ_PROJETO, "back_end")
for caminho in (RAIZ_PROJETO, PASTA_BACKEND):
    if caminho not in sys.path:
        sys.path.insert(0, caminho)

from back_end.caixa import CaixaRU
from back_end.pedidos import MetodoPagamento, Pedido, criar_cardapio_padrao
from back_end.usuarios import Aluno, Externo, Servidor, Usuario


class TelaSistemaRU(tk.Tk):
    """@brief Janela principal responsiva com abas separadas para Usuário e Caixa RU."""

    LARGURA_QUEBRA_MOBILE = 760

    def __init__(self) -> None:
        super().__init__()
        self.title("Sistema Digital do RU — UTFPR")

        # Instanciação direta dos objetos da camada de lógica
        self.cardapio = criar_cardapio_padrao()
        self.caixa = CaixaRU()
        self.pedido_atual: Pedido | None = None
        self.pedido_em_conferencia_caixa: Pedido | None = None
        self.historico_pedidos: list[Pedido] = []
        self.itens_selecionados_entrega: set[int] = set()
        self.proximo_id_pedido = 1

        self._logo_original: tk.PhotoImage | None = None
        self.imagem_logo: tk.PhotoImage | None = None
        self._fator_logo_atual: int | None = None
        self._modo_layout_atual: str | None = None
        self._ultima_largura: int = 0

        self._configurar_geometria_adaptativa()
        self._criar_container_rolavel()
        self._montar_cabecalho()
        self._montar_abas_sistema()
        self._montar_rodape()
        self._preencher_lista_cardapio()

        self.bind("<Configure>", self._ao_redimensionar_janela)

    def _configurar_geometria_adaptativa(self) -> None:
        """@brief Ajusta o tamanho inicial da janela conforme a resolução do aparelho."""
        largura_aparelho = self.winfo_screenwidth()
        altura_aparelho = self.winfo_screenheight()

        largura_inicial = min(1040, max(340, int(largura_aparelho * 0.92)))
        altura_inicial = min(760, max(480, int(altura_aparelho * 0.88)))

        pos_x = max(0, (largura_aparelho - largura_inicial) // 2)
        pos_y = max(0, (altura_aparelho - altura_inicial) // 2)

        self.geometry(f"{largura_inicial}x{altura_inicial}+{pos_x}+{pos_y}")
        self.minsize(330, 460)

    def _criar_container_rolavel(self) -> None:
        """@brief Cria área com rolagem vertical para telas pequenas (celular/tablet)."""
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
        """@brief Permite rolar a tela verticalmente com o mouse ou touchpad."""
        if self.canvas_principal.bbox("all"):
            self.canvas_principal.yview_scroll(int(-1 * (evento.delta / 120)), "units")

    def _montar_cabecalho(self) -> None:
        """@brief Posiciona a logo da UTFPR e o título institucional no topo da janela."""
        painel_superior = tk.Frame(self.painel_rolavel, padx=12, pady=8)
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
            text="Sistema Digital do Restaurante Universitário — UTFPR",
            font=("Arial", 12, "bold"),
            justify="center",
            pady=4,
        )
        self.rotulo_titulo.pack(side="top", fill="x")

    def _atualizar_escala_logo(self, largura_disponivel: int) -> None:
        """@brief Ajusta proporcionalmente a logo da UTFPR para não cortar nas bordas."""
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

    def _montar_abas_sistema(self) -> None:
        """@brief Cria o controle de abas separando a tela do Usuário da tela do Caixa RU."""
        self.notebook = ttk.Notebook(self.painel_rolavel)
        self.notebook.pack(expand=True, fill="both", padx=14, pady=4)

        self.aba_usuario = tk.Frame(self.notebook)
        self.aba_caixa = tk.Frame(self.notebook)

        self.notebook.add(self.aba_usuario, text="  🛒 Área do Usuário (Compra)  ")
        self.notebook.add(self.aba_caixa, text="  🧾 Área do Caixa RU (Leitura e Entrega)  ")

        self._montar_tela_usuario()
        self._montar_tela_caixa()

    def _montar_tela_usuario(self) -> None:
        """@brief Monta exclusivamente a interface de compra e pagamento do usuário."""
        self.painel_conteudo = tk.Frame(self.aba_usuario, padx=6, pady=8)
        self.painel_conteudo.pack(expand=True, fill="both")

        # ---------------- BLOCO 1: USUÁRIO E CARDÁPIO ----------------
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
            text=" 2. Resumo do Pedido e Pagamento ",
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
            MetodoPagamento.DINHEIRO_ESPECIE.value,
            MetodoPagamento.PIX.value,
            MetodoPagamento.CARTAO.value,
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
            command=self.processar_pagamento,
        )
        self.botao_pagar.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 2))

    def _montar_tela_caixa(self) -> None:
        """@brief Tela exclusiva do Caixa RU: leitura de código, vínculo com RA/ID/Externo e seleção de entrega."""
        container_caixa = tk.Frame(self.aba_caixa, padx=10, pady=10)
        container_caixa.pack(expand=True, fill="both")
        container_caixa.columnconfigure(0, weight=1)

        # 1. LEITURA DO CÓDIGO DA COMPRA OU RA/ID/CÓDIGO EXTERNO
        quadro_leitura = tk.LabelFrame(
            container_caixa,
            text=" 1. Leitura do Código da Compra ou RA / ID / Código Externo ",
            font=("Arial", 10, "bold"),
            padx=12,
            pady=10,
        )
        quadro_leitura.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        quadro_leitura.columnconfigure(1, weight=1)

        tk.Label(
            quadro_leitura,
            text="Código Compra / RA / ID:",
            font=("Arial", 9, "bold"),
        ).grid(row=0, column=0, sticky="w", pady=4)

        self.campo_codigo_retirada = tk.Entry(quadro_leitura, font=("Arial", 11))
        self.campo_codigo_retirada.grid(row=0, column=1, sticky="ew", padx=8, pady=4)
        self.campo_codigo_retirada.bind("<Return>", lambda _e: self.buscar_pedido_no_caixa())

        self.botao_buscar_codigo = tk.Button(
            quadro_leitura,
            text="Ler / Buscar Pedido",
            bg="#FFCC00",
            fg="#111111",
            font=("Arial", 9, "bold"),
            padx=10,
            command=self.buscar_pedido_no_caixa,
        )
        self.botao_buscar_codigo.grid(row=0, column=2, sticky="e", pady=4)

        # 2. VÍNCULO DO CLIENTE E PRODUTOS PARA RETIRADA/ENTREGA
        quadro_conferencia = tk.LabelFrame(
            container_caixa,
            text=" 2. Vínculo do Cliente e Seleção de Itens para Entrega ",
            font=("Arial", 10, "bold"),
            padx=12,
            pady=10,
        )
        quadro_conferencia.grid(row=1, column=0, sticky="nsew", pady=(0, 8))
        quadro_conferencia.columnconfigure(0, weight=1)
        container_caixa.rowconfigure(1, weight=1)

        self.rotulo_vinculo_caixa = tk.Label(
            quadro_conferencia,
            text="Aguardando leitura do código da compra ou seleção na fila abaixo...",
            font=("Arial", 9, "bold"),
            fg="#222222",
            anchor="w",
            justify="left",
        )
        self.rotulo_vinculo_caixa.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        self.lista_itens_entrega_caixa = tk.Listbox(
            quadro_conferencia, height=6, font=("Arial", 10), selectmode=tk.SINGLE
        )
        self.lista_itens_entrega_caixa.grid(row=1, column=0, sticky="nsew", pady=4)
        quadro_conferencia.rowconfigure(1, weight=1)
        self.lista_itens_entrega_caixa.bind(
            "<Double-Button-1>", lambda _e: self.alternar_selecao_item_entrega()
        )
        self.lista_itens_entrega_caixa.bind(
            "<space>", lambda _e: self.alternar_selecao_item_entrega()
        )

        barra_acoes_itens = tk.Frame(quadro_conferencia)
        barra_acoes_itens.grid(row=2, column=0, sticky="ew", pady=(6, 0))

        self.botao_marcar_item = tk.Button(
            barra_acoes_itens,
            text="Marcar / Desmarcar Item",
            command=self.alternar_selecao_item_entrega,
        )
        self.botao_marcar_item.pack(side="left", padx=(0, 6))

        self.botao_marcar_todos = tk.Button(
            barra_acoes_itens,
            text="Selecionar Todos os Itens",
            command=self.selecionar_todos_itens_entrega,
        )
        self.botao_marcar_todos.pack(side="left")

        self.botao_retirar = tk.Button(
            barra_acoes_itens,
            text="Confirmar Entrega dos Itens Selecionados",
            bg="#1565C0",
            fg="#FFFFFF",
            font=("Arial", 9, "bold"),
            padx=12,
            command=self.confirmar_entrega_pedido,
        )
        self.botao_retirar.pack(side="right")

        # 3. FILA DE PEDIDOS DA SESSÃO
        quadro_fila = tk.LabelFrame(
            container_caixa,
            text=" 3. Pedidos Registrados na Sessão (Clique para abrir na conferência) ",
            font=("Arial", 9, "bold"),
            padx=10,
            pady=6,
        )
        quadro_fila.grid(row=2, column=0, sticky="ew")

        self.lista_pedidos_caixa = tk.Listbox(quadro_fila, height=5, font=("Arial", 9))
        self.lista_pedidos_caixa.pack(fill="x", expand=True)
        self.lista_pedidos_caixa.bind("<<ListboxSelect>>", self._ao_selecionar_pedido_caixa)

    def _montar_rodape(self) -> None:
        """@brief Exibe mensagens de feedback e botão para iniciar novo atendimento."""
        painel_inferior = tk.Frame(self.painel_rolavel, padx=14, pady=10)
        painel_inferior.pack(side="bottom", fill="x")
        painel_inferior.columnconfigure(0, weight=1)

        self.rotulo_mensagem_sistema = tk.Label(
            painel_inferior,
            text="Preencha os dados do usuário e selecione um item do cardápio para começar.",
            fg="#333333",
            anchor="w",
            justify="left",
        )
        self.rotulo_mensagem_sistema.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.botao_novo_atendimento = tk.Button(
            painel_inferior,
            text="Novo Atendimento",
            command=self.reiniciar_atendimento,
        )
        self.botao_novo_atendimento.grid(row=0, column=1, sticky="e")

    def _ao_redimensionar_janela(self, evento: tk.Event) -> None:
        """@brief Alterna entre 1 coluna (mobile/tablet) e 2 colunas (notebook)."""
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
        self.rotulo_vinculo_caixa.config(wraplength=max(260, largura_atual - 80))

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
        """@brief Carrega os itens do cardápio da camada lógica na lista visual."""
        self.lista_cardapio.delete(0, tk.END)
        for item in self.cardapio.itens:
            self.lista_cardapio.insert(
                tk.END, f"[{item.id_item:02d}] {item.nome} — R$ {item.preco:.2f}"
            )

    def _atualizar_dica_identificador(self, perfil: str) -> None:
        """@brief Atualiza o rótulo do campo identificador conforme o perfil."""
        if perfil == "Aluno":
            self.rotulo_identificador.config(text="RA (7 dígitos):")
        elif perfil == "Servidor":
            self.rotulo_identificador.config(text="ID Servidor (8 dígitos):")
        else:
            self.rotulo_identificador.config(text="Código Externo:")

    def _ao_trocar_forma_pagamento(self, _metodo: str) -> None:
        """@brief Atualiza o valor preenchido ao alternar a forma de pagamento."""
        if self.pedido_atual is not None and self.pedido_atual.status == "aguardando_pagamento":
            self._preencher_valor_a_pagar()

    def _preencher_valor_a_pagar(self) -> None:
        """@brief Preenche o campo Valor Recebido com o total calculado pelo Pedido."""
        if self.pedido_atual is None:
            return
        self.campo_valor_pago.delete(0, tk.END)
        self.campo_valor_pago.insert(0, f"{self.pedido_atual.valor_total:.2f}")

    def _criar_usuario_selecionado(self) -> Usuario:
        """@brief Instancia diretamente a subclasse correspondente ao perfil escolhido."""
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
        """@brief Ouvinte do botão Adicionar: delega criação e validação à camada lógica."""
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
                self.pedido_atual = Pedido(self.proximo_id_pedido, usuario)
                self.historico_pedidos.append(self.pedido_atual)
                self.proximo_id_pedido += 1
                self._alternar_campos_usuario(habilitado=False)

            indice_selecionado = selecao[0]
            item_escolhido = self.cardapio.itens[indice_selecionado]
            self.pedido_atual.adicionar_item(item_escolhido, quantidade)

            self._atualizar_resumo_pedido()
            self._atualizar_fila_caixa()
            self._preencher_valor_a_pagar()
            self.rotulo_mensagem_sistema.config(
                text=f"Item [{item_escolhido.id_item:02d}] '{item_escolhido.nome}' (x{quantidade}) "
                     f"vinculado a {self.pedido_atual.usuario.gerar_codigo_identificacao()}.",
                fg="#006600",
            )
        except ValueError as erro:
            self.mostrar_erro(str(erro))

    def _obter_enum_pagamento(self, texto_metodo: str) -> MetodoPagamento:
        """@brief Converte o texto selecionado na tela para o Enum MetodoPagamento."""
        for metodo in MetodoPagamento:
            if metodo.value == texto_metodo:
                return metodo
        raise ValueError(f"Forma de pagamento inválida: {texto_metodo}")

    def processar_pagamento(self) -> None:
        """@brief Ouvinte do pagamento: envia os dados ao CaixaRU e exibe o comprovante vinculado."""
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
            metodo_enum = self._obter_enum_pagamento(self.metodo_selecionado.get())
            troco = self.caixa.registrar_pagamento_pedido(
                self.pedido_atual, metodo_enum, valor_recebido
            )

            self._atualizar_resumo_pedido()
            self._atualizar_fila_caixa()

            codigos_itens = ", ".join(
                f"[{item.id_item:02d}] {item.nome} (x{qtd})"
                for item, qtd in self.pedido_atual.itens
            )

            detalhe_troco = (
                f"\nTroco: R$ {troco:.2f}"
                if metodo_enum == MetodoPagamento.DINHEIRO_ESPECIE
                else ""
            )

            messagebox.showinfo(
                "Pagamento Confirmado — RU UTFPR",
                f"Pagamento via {metodo_enum.value} confirmado!{detalhe_troco}\n\n"
                f"Vínculo do Usuário: {self.pedido_atual.usuario.gerar_codigo_identificacao()}\n"
                f"Produtos Comprados: {codigos_itens}\n"
                f"Código da Compra para Retirada: {self.pedido_atual.codigo_retirada}",
            )
            self.rotulo_mensagem_sistema.config(
                text=   f"Pagamento confirmado! Código da compra: {self.pedido_atual.codigo_retirada} "
                        f"(vinculado a {self.pedido_atual.usuario.gerar_codigo_identificacao()}).",
                fg="#006600",
            )
        except ValueError as erro:
            self.mostrar_erro(str(erro))

    # ==================== MÉTODOS EXCLUSIVOS DO CAIXA RU ====================

    def _carregar_pedido_para_conferencia_caixa(self, pedido: Pedido) -> None:
        """@brief Exibe na tela do Caixa o vínculo completo (RA/ID/Externo + Código Compra) e os produtos."""
        self.pedido_em_conferencia_caixa = pedido
        self.itens_selecionados_entrega = set(range(len(pedido.itens)))

        usuario = pedido.usuario
        codigo_usuario = usuario.gerar_codigo_identificacao()
        status_formatado = pedido.status.replace("_", " ").upper()

        self.rotulo_vinculo_caixa.config(
            text=(
                f"Cliente: {usuario.nome}  |  Vínculo: {codigo_usuario}\n"
                f"Código da Compra: {pedido.codigo_retirada}  |  "
                f"Total: R$ {pedido.valor_total:.2f}  |  Status: {status_formatado}"
            ),
            fg="#0D47A1",
        )
        self._renderizar_itens_conferencia_caixa()

    def _renderizar_itens_conferencia_caixa(self) -> None:
        """@brief Desenha a lista de produtos da compra com caixas de seleção [✔] / [ ]."""
        self.lista_itens_entrega_caixa.delete(0, tk.END)
        pedido = self.pedido_em_conferencia_caixa
        if pedido is None:
            return

        ja_retirado = pedido.status == "retirado"
        for idx, (item, qtd) in enumerate(pedido.itens):
            if ja_retirado:
                marcador = "[ENTREGUE]"
            else:
                marcador = "[✔]" if idx in self.itens_selecionados_entrega else "[   ]"
            subtotal = item.preco * qtd
            self.lista_itens_entrega_caixa.insert(
                tk.END,
                f"{marcador}  [{item.id_item:02d}] {qtd}x {item.nome} — R$ {subtotal:.2f}",
            )

    def buscar_pedido_no_caixa(self) -> None:
        """@brief Lê o código da compra ou o RA/ID/Código Externo e mostra os produtos vinculados."""
        termo = self.campo_codigo_retirada.get().strip().upper()
        if not termo:
            self.mostrar_erro("Digite ou leia o Código da Compra ou o RA / ID / Código Externo.")
            return

        pedido_encontrado: Pedido | None = None
        for pedido in reversed(self.historico_pedidos):
            cod_compra = pedido.codigo_retirada.strip().upper()
            cod_usuario = pedido.usuario.gerar_codigo_identificacao().strip().upper()
            # Verifica tanto pelo código da compra quanto pelo RA/ID/Código Externo completo ou numérico
            if (
                termo == cod_compra
                or termo == cod_usuario
                or termo in cod_usuario.split(":")[-1].strip()
            ):
                pedido_encontrado = pedido
                break

        if pedido_encontrado is None:
            self.mostrar_erro(
                f"Nenhum pedido encontrado para '{termo}'. Verifique o código da compra ou o RA/ID."
            )
            return

        self._carregar_pedido_para_conferencia_caixa(pedido_encontrado)
        self.rotulo_mensagem_sistema.config(
            text =  f"Pedido #{pedido_encontrado.id_pedido:02d} carregado no Caixa — "
                    f"{pedido_encontrado.usuario.gerar_codigo_identificacao()} | "
                    f"Código: {pedido_encontrado.codigo_retirada}",
            fg="#006600",
        )

    def alternar_selecao_item_entrega(self) -> None:
        """@brief Marca ou desmarca um produto específico para retirada/entrega."""
        pedido = self.pedido_em_conferencia_caixa
        if pedido is None:
            return
        if pedido.status == "retirado":
            self.mostrar_erro("Este pedido já foi totalmente entregue.")
            return

        selecao = self.lista_itens_entrega_caixa.curselection()
        if not selecao:
            self.mostrar_erro("Clique em um item da lista acima para marcar ou desmarcar.")
            return

        idx = selecao[0]
        if idx in self.itens_selecionados_entrega:
            self.itens_selecionados_entrega.remove(idx)
        else:
            self.itens_selecionados_entrega.add(idx)

        self._renderizar_itens_conferencia_caixa()
        self.lista_itens_entrega_caixa.selection_set(idx)

    def selecionar_todos_itens_entrega(self) -> None:
        """@brief Marca todos os produtos da compra para entrega."""
        pedido = self.pedido_em_conferencia_caixa
        if pedido is None or pedido.status == "retirado":
            return
        self.itens_selecionados_entrega = set(range(len(pedido.itens)))
        self._renderizar_itens_conferencia_caixa()

    def _ao_selecionar_pedido_caixa(self, _evento: tk.Event) -> None:
        """@brief Ao clicar em um pedido da fila, carrega o vínculo e os produtos na conferência."""
        selecao = self.lista_pedidos_caixa.curselection()
        if not selecao:
            return
        pedido = self.historico_pedidos[selecao[0]]
        self.campo_codigo_retirada.delete(0, tk.END)
        self.campo_codigo_retirada.insert(0, pedido.codigo_retirada)
        self._carregar_pedido_para_conferencia_caixa(pedido)

    def confirmar_entrega_pedido(self) -> None:
        """@brief Valida o código da compra no CaixaRU e confirma a entrega dos itens selecionados."""
        pedido = self.pedido_em_conferencia_caixa
        if pedido is None:
            self.buscar_pedido_no_caixa()
            pedido = self.pedido_em_conferencia_caixa
            if pedido is None:
                return

        if not self.itens_selecionados_entrega:
            self.mostrar_erro("Selecione pelo menos um produto na lista para entregar ao cliente.")
            return

        if len(self.itens_selecionados_entrega) < len(pedido.itens):
            continuar = messagebox.askyesno(
                "Entrega Parcial — Conferência",
                f"Você selecionou {len(self.itens_selecionados_entrega)} de {len(pedido.itens)} "
                f"item(ns) deste pedido.\nDeseja confirmar a baixa e entrega do pedido agora?",
            )
            if not continuar:
                return

        codigo_para_validar = self.campo_codigo_retirada.get().strip() or pedido.codigo_retirada
        try:
            self.caixa.confirmar_retirada(pedido, codigo_para_validar)

            itens_entregues = "\n".join(
                f"• [{pedido.itens[i][0].id_item:02d}] {pedido.itens[i][1]}x {pedido.itens[i][0].nome}"
                for i in sorted(self.itens_selecionados_entrega)
            )

            if self.pedido_atual is pedido:
                self._atualizar_resumo_pedido()
            self._atualizar_fila_caixa()
            self._carregar_pedido_para_conferencia_caixa(pedido)
            self.campo_codigo_retirada.delete(0, tk.END)

            self.rotulo_mensagem_sistema.config(
                text=f"Pedido #{pedido.id_pedido:02d} entregue para "
                     f"{pedido.usuario.gerar_codigo_identificacao()}!",
                fg="#006600",
            )
            messagebox.showinfo(
                "Entrega Confirmada — Caixa RU",
                f"Refeição liberada com sucesso!\n\n"
                f"Cliente: {pedido.usuario.nome}\n"
                f"Vínculo: {pedido.usuario.gerar_codigo_identificacao()}\n"
                f"Código da Compra: {pedido.codigo_retirada}\n\n"
                f"Itens Entregues:\n{itens_entregues}",
            )
        except ValueError as erro:
            self.mostrar_erro(str(erro))

    # ==================== ATUALIZAÇÕES VISUAIS GERAIS ====================

    def _atualizar_resumo_pedido(self) -> None:
        """@brief Atualiza os elementos visuais da aba do Usuário."""
        if self.pedido_atual is None:
            return

        usuario = self.pedido_atual.usuario
        codigo_usuario = usuario.gerar_codigo_identificacao()

        self.rotulo_usuario_ativo.config(
            text=f"Usuário: {usuario.nome} ({codigo_usuario})"
        )
        self.rotulo_status_pedido.config(
            text=f"Status: {self.pedido_atual.status.replace('_', ' ').upper()} | "
                 f"Código: {self.pedido_atual.codigo_retirada}"
        )

        self.lista_itens_pedido.delete(0, tk.END)
        for item, qtd in self.pedido_atual.itens:
            subtotal = item.preco * qtd
            self.lista_itens_pedido.insert(
                tk.END,
                f"[{codigo_usuario} | Item {item.id_item:02d}] {qtd}x {item.nome} — R$ {subtotal:.2f}",
            )

        self.rotulo_valor_total.config(
            text=f"Total do Pedido: R$ {self.pedido_atual.valor_total:.2f}"
        )

    def _atualizar_fila_caixa(self) -> None:
        """@brief Atualiza a fila de pedidos na aba exclusiva do Caixa RU."""
        self.lista_pedidos_caixa.delete(0, tk.END)
        for ped in self.historico_pedidos:
            status_formatado = ped.status.replace("_", " ").upper()
            self.lista_pedidos_caixa.insert(
                tk.END,
                f"#{ped.id_pedido:02d} | Cód: {ped.codigo_retirada} | "
                f"{ped.usuario.nome} ({ped.usuario.gerar_codigo_identificacao()}) | "
                f"R$ {ped.valor_total:.2f} [{status_formatado}]",
            )

    def _alternar_campos_usuario(self, habilitado: bool) -> None:
        """@brief Bloqueia ou libera os campos cadastrais durante um pedido aberto."""
        estado = "normal" if habilitado else "disabled"
        self.campo_nome.config(state=estado)
        self.campo_email.config(state=estado)
        self.campo_identificador.config(state=estado)
        self.seletor_perfil.config(state=estado)

    def reiniciar_atendimento(self) -> None:
        """@brief Prepara a aba do usuário para um novo pedido sem apagar o histórico do Caixa."""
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
            text="Pronto para novo atendimento.", fg="#333333"
        )
        self.notebook.select(self.aba_usuario)
        self.campo_nome.focus()

    def mostrar_erro(self, mensagem: str) -> None:
        """@brief Exibe exceções capturadas da camada lógica em diálogo visual."""
        self.rotulo_mensagem_sistema.config(text=mensagem, fg="#CC0000")
        messagebox.showerror("Atenção — Sistema RU UTFPR", mensagem)


if __name__ == "__main__":
    TelaSistemaRU().mainloop()