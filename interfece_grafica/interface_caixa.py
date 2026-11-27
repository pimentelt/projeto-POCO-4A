"""@file interface_caixa.py
@brief Interface gráfica exclusiva do operador do Caixa do RU (UTFPR).
@details Lê o código da compra ou o RA/ID/Código Externo do cliente, exibe o vínculo
         cadastral, lista os produtos adquiridos, permite selecionar os itens entregues
         e atualiza a fila de compras automaticamente a cada 15 segundos.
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
from back_end.pedidos import ItemCardapio, MetodoPagamento, Pedido
from back_end.usuarios import Aluno, Externo, Servidor, Usuario

ARQUIVO_SINCRONIZACAO = os.path.join(RAIZ_PROJETO, "pedidos_sessao.json")
INTERVALO_ATUALIZACAO_MS = 15000  # 15 segundos


class TelaCaixaRU(tk.Tk):
    """@brief Janela operacional exclusiva para o Caixa do Restaurante Universitário."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Sistema Digital do RU — Operação do Caixa RU")

        self.caixa = CaixaRU()
        self.registros_pedidos: list[dict] = []
        self.pedido_selecionado: Pedido | None = None
        self.registro_atual: dict | None = None
        self.itens_selecionados_entrega: set[int] = set()

        self._logo_original: tk.PhotoImage | None = None
        self.imagem_logo: tk.PhotoImage | None = None
        self._fator_logo_atual: int | None = None
        self._ultima_largura: int = 0

        self._configurar_geometria_adaptativa()
        self._montar_cabecalho()
        self._montar_area_caixa()
        self._montar_rodape()

        self.atualizar_fila_sessao()
        self._agendar_atualizacao_automatica()

        self.bind("<Configure>", self._ao_redimensionar_janela)

    def _agendar_atualizacao_automatica(self) -> None:
        """@brief Agenda a próxima leitura automática da fila de pedidos em 15 segundos."""
        self.after(INTERVALO_ATUALIZACAO_MS, self._executar_atualizacao_automatica)

    def _executar_atualizacao_automatica(self) -> None:
        """@brief Atualiza a fila de compras sem interromper o pedido em conferência."""
        self.atualizar_fila_sessao(preservar_selecao=True)
        self._agendar_atualizacao_automatica()

    def _configurar_geometria_adaptativa(self) -> None:
        largura_aparelho = self.winfo_screenwidth()
        altura_aparelho = self.winfo_screenheight()

        largura_inicial = min(960, max(360, int(largura_aparelho * 0.88)))
        altura_inicial = min(720, max(480, int(altura_aparelho * 0.86)))

        pos_x = max(0, (largura_aparelho - largura_inicial) // 2)
        pos_y = max(0, (altura_aparelho - altura_inicial) // 2)

        self.geometry(f"{largura_inicial}x{altura_inicial}+{pos_x}+{pos_y}")
        self.minsize(350, 460)

    def _montar_cabecalho(self) -> None:
        painel_superior = tk.Frame(self, padx=12, pady=8)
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
            text="Restaurante Universitário — Terminal Exclusivo do Caixa RU",
            font=("Arial", 12, "bold"),
            fg="#0D47A1",
            justify="center",
            pady=4,
        )
        self.rotulo_titulo.pack(side="top", fill="x")

    def _atualizar_escala_logo(self, largura_disponivel: int) -> None:
        if self._logo_original is None:
            self.rotulo_logo.config(
                text="UTFPR — Universidade Tecnológica Federal do Paraná",
                font=("Arial", 11, "bold"),
            )
            return

        largura_alvo = min(220, max(130, int(largura_disponivel * 0.40)))
        fator_escala = max(1, self._logo_original.width() // largura_alvo)

        if fator_escala != self._fator_logo_atual:
            self._fator_logo_atual = fator_escala
            self.imagem_logo = self._logo_original.subsample(fator_escala, fator_escala)
            self.rotulo_logo.config(image=self.imagem_logo)

    def _montar_area_caixa(self) -> None:
        container = tk.Frame(self, padx=14, pady=6)
        container.pack(expand=True, fill="both")
        container.columnconfigure(0, weight=1)

        # 1. LEITURA DO CÓDIGO DA COMPRA OU RA / ID / CÓDIGO EXTERNO
        quadro_leitura = tk.LabelFrame(
            container,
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

        self.campo_busca = tk.Entry(quadro_leitura, font=("Arial", 11))
        self.campo_busca.grid(row=0, column=1, sticky="ew", padx=8, pady=4)
        self.campo_busca.bind("<Return>", lambda _e: self.buscar_pedido())
        self.campo_busca.focus()

        self.botao_ler = tk.Button(
            quadro_leitura,
            text="Ler / Buscar Compra",
            bg="#FFCC00",
            fg="#111111",
            font=("Arial", 9, "bold"),
            padx=12,
            command=self.buscar_pedido,
        )
        self.botao_ler.grid(row=0, column=2, sticky="e", pady=4)

        # 2. VÍNCULO DO CLIENTE E PRODUTOS PARA ENTREGA
        quadro_conferencia = tk.LabelFrame(
            container,
            text=" 2. Vínculo do Cliente e Seleção de Itens para Entrega ",
            font=("Arial", 10, "bold"),
            padx=12,
            pady=10,
        )
        quadro_conferencia.grid(row=1, column=0, sticky="nsew", pady=(0, 8))
        quadro_conferencia.columnconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)

        self.rotulo_vinculo = tk.Label(
            quadro_conferencia,
            text="Aguardando leitura do código da compra ou seleção na fila abaixo...",
            font=("Arial", 9, "bold"),
            fg="#222222",
            anchor="w",
            justify="left",
        )
        self.rotulo_vinculo.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        self.lista_itens_entrega = tk.Listbox(
            quadro_conferencia, height=7, font=("Arial", 10), selectmode=tk.SINGLE
        )
        self.lista_itens_entrega.grid(row=1, column=0, sticky="nsew", pady=4)
        quadro_conferencia.rowconfigure(1, weight=1)
        self.lista_itens_entrega.bind(
            "<Double-Button-1>", lambda _e: self.alternar_selecao_item()
        )
        self.lista_itens_entrega.bind(
            "<space>", lambda _e: self.alternar_selecao_item()
        )

        barra_acoes = tk.Frame(quadro_conferencia)
        barra_acoes.grid(row=2, column=0, sticky="ew", pady=(6, 0))

        tk.Button(
            barra_acoes,
            text="Marcar / Desmarcar Item",
            command=self.alternar_selecao_item,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            barra_acoes,
            text="Selecionar Todos",
            command=self.selecionar_todos_itens,
        ).pack(side="left")

        self.botao_confirmar_entrega = tk.Button(
            barra_acoes,
            text="Confirmar Retirada e Entregar ao Cliente",
            bg="#1565C0",
            fg="#FFFFFF",
            font=("Arial", 9, "bold"),
            padx=12,
            command=self.confirmar_entrega,
        )
        self.botao_confirmar_entrega.pack(side="right")

        # 3. FILA DE COMPRAS REGISTRADAS
        quadro_fila = tk.LabelFrame(
            container,
            text=" 3. Compras Recebidas no Sistema (Atualiza a cada 15s — Clique para conferir) ",
            font=("Arial", 9, "bold"),
            padx=10,
            pady=6,
        )
        quadro_fila.grid(row=2, column=0, sticky="ew")
        quadro_fila.columnconfigure(0, weight=1)

        self.lista_fila_compras = tk.Listbox(quadro_fila, height=5, font=("Arial", 9))
        self.lista_fila_compras.grid(row=0, column=0, sticky="ew")
        self.lista_fila_compras.bind("<<ListboxSelect>>", self._ao_selecionar_na_fila)

        tk.Button(
            quadro_fila,
            text="Atualizar Agora",
            command=lambda: self.atualizar_fila_sessao(preservar_selecao=True),
        ).grid(row=0, column=1, sticky="ns", padx=(8, 0))

    def _montar_rodape(self) -> None:
        painel_inferior = tk.Frame(self, padx=14, pady=10)
        painel_inferior.pack(side="bottom", fill="x")
        painel_inferior.columnconfigure(0, weight=1)

        self.rotulo_status = tk.Label(
            painel_inferior,
            text="Caixa pronto (sincronização automática a cada 15s). Leia o código da compra ou o RA/ID.",
            fg="#333333",
            anchor="w",
            justify="left",
        )
        self.rotulo_status.grid(row=0, column=0, sticky="ew")

    def _ao_redimensionar_janela(self, evento: tk.Event) -> None:
        if evento.widget is not self:
            return
        largura_atual = evento.width
        if largura_atual == self._ultima_largura:
            return
        self._ultima_largura = largura_atual
        self._atualizar_escala_logo(largura_atual)
        self.rotulo_titulo.config(wraplength=max(260, largura_atual - 40))
        self.rotulo_vinculo.config(wraplength=max(260, largura_atual - 80))

    def _reconstruir_pedido_backend(self, registro: dict) -> Pedido:
        """@brief Reconstrói o objeto Pedido da camada back_end a partir do registro da compra."""
        dados_usr = registro["usuario"]
        perfil = dados_usr["perfil"]
        nome = dados_usr["nome"]
        email = dados_usr["email"]
        ident = dados_usr["identificador_bruto"]

        usuario: Usuario
        if perfil == "Aluno":
            usuario = Aluno(nome, email, ident)
        elif perfil == "Servidor":
            usuario = Servidor(nome, email, ident)
        else:
            usuario = Externo(nome, email, ident)

        pedido = Pedido(int(registro["id_pedido"]), usuario)
        for item_dict in registro["itens"]:
            item_obj = ItemCardapio(
                int(item_dict["id_item"]),
                item_dict["nome"],
                float(item_dict["preco"]),
            )
            pedido.adicionar_item(item_obj, int(item_dict["quantidade"]))

        pedido._codigo_retirada = registro["codigo_retirada"]
        if registro["status"] in ("pago", "retirado", "aguardando_retirada"):
            self.caixa.registrar_pagamento_pedido(
                pedido, MetodoPagamento.PIX, pedido.valor_total
            )
        if registro["status"] == "retirado":
            self.caixa.confirmar_retirada(pedido, pedido.codigo_retirada)

        return pedido

    def atualizar_fila_sessao(self, preservar_selecao: bool = False) -> None:
        """@brief Carrega as compras registradas pela interface do Usuário."""
        codigo_selecionado_antes = None
        if preservar_selecao:
            selecao_atual = self.lista_fila_compras.curselection()
            if selecao_atual and selecao_atual[0] < len(self.registros_pedidos):
                codigo_selecionado_antes = self.registros_pedidos[selecao_atual[0]].get(
                    "codigo_retirada"
                )

        self.registros_pedidos = []
        if os.path.exists(ARQUIVO_SINCRONIZACAO):
            try:
                with open(ARQUIVO_SINCRONIZACAO, "r", encoding="utf-8") as arq:
                    self.registros_pedidos = json.load(arq)
            except (OSError, json.JSONDecodeError):
                self.registros_pedidos = []

        self.lista_fila_compras.delete(0, tk.END)
        indice_para_restaurar = None

        for idx, reg in enumerate(self.registros_pedidos):
            status_fmt = reg["status"].replace("_", " ").upper()
            usr = reg["usuario"]
            self.lista_fila_compras.insert(
                tk.END,
                f"#{int(reg['id_pedido']):02d} | Cód: {reg['codigo_retirada']} | "
                f"{usr['nome']} ({usr['vinculo']}) | R$ {reg['valor_total']:.2f} [{status_fmt}]",
            )
            if codigo_selecionado_antes and reg.get("codigo_retirada") == codigo_selecionado_antes:
                indice_para_restaurar = idx

        if indice_para_restaurar is not None:
            self.lista_fila_compras.selection_set(indice_para_restaurar)

    def buscar_pedido(self) -> None:
        """@brief Busca a compra pelo Código da Compra ou pelo RA / ID / Código Externo."""
        self.atualizar_fila_sessao(preservar_selecao=True)
        termo = self.campo_busca.get().strip().upper()
        if not termo:
            self.mostrar_erro("Digite ou leia o Código da Compra ou o RA / ID / Código Externo.")
            return

        encontrado: dict | None = None
        for reg in reversed(self.registros_pedidos):
            cod_compra = reg["codigo_retirada"].strip().upper()
            vinculo = reg["usuario"]["vinculo"].strip().upper()
            ident_bruto = reg["usuario"]["identificador_bruto"].strip().upper()

            if termo in (cod_compra, vinculo, ident_bruto):
                encontrado = reg
                break

        if encontrado is None:
            self.mostrar_erro(
                f"Nenhuma compra encontrada para '{termo}'. Confira o código ou o RA/ID."
            )
            return

        self._carregar_registro_na_tela(encontrado)
        self.rotulo_status.config(
            text=f"Compra {encontrado['codigo_retirada']} carregada — "
                 f"Vínculo: {encontrado['usuario']['vinculo']}.",
            fg="#006600",
        )

    def _carregar_registro_na_tela(self, registro: dict) -> None:
        self.registro_atual = registro
        self.pedido_selecionado = self._reconstruir_pedido_backend(registro)
        self.itens_selecionados_entrega = set(range(len(self.pedido_selecionado.itens)))

        usr = registro["usuario"]
        status_fmt = self.pedido_selecionado.status.replace("_", " ").upper()
        self.rotulo_vinculo.config(
            text=(
                f"Cliente: {usr['nome']}  |  Vínculo: {usr['vinculo']}\n"
                f"Código da Compra: {registro['codigo_retirada']}  |  "
                f"Total: R$ {self.pedido_selecionado.valor_total:.2f}  |  Status: {status_fmt}"
            ),
            fg="#0D47A1",
        )
        self._renderizar_lista_itens()

    def _renderizar_lista_itens(self) -> None:
        self.lista_itens_entrega.delete(0, tk.END)
        if self.pedido_selecionado is None:
            return

        ja_retirado = self.pedido_selecionado.status == "retirado"
        for idx, (item, qtd) in enumerate(self.pedido_selecionado.itens):
            if ja_retirado:
                marcador = "[ENTREGUE]"
            else:
                marcador = "[✔]" if idx in self.itens_selecionados_entrega else "[   ]"
            subtotal = item.preco * qtd
            self.lista_itens_entrega.insert(
                tk.END,
                f"{marcador}  [{item.id_item:02d}] {qtd}x {item.nome} — R$ {subtotal:.2f}",
            )

    def alternar_selecao_item(self) -> None:
        if self.pedido_selecionado is None:
            return
        if self.pedido_selecionado.status == "retirado":
            self.mostrar_erro("Este pedido já foi entregue ao cliente.")
            return

        selecao = self.lista_itens_entrega.curselection()
        if not selecao:
            self.mostrar_erro("Selecione um produto na lista para marcar ou desmarcar.")
            return

        idx = selecao[0]
        if idx in self.itens_selecionados_entrega:
            self.itens_selecionados_entrega.remove(idx)
        else:
            self.itens_selecionados_entrega.add(idx)

        self._renderizar_lista_itens()
        self.lista_itens_entrega.selection_set(idx)

    def selecionar_todos_itens(self) -> None:
        if self.pedido_selecionado is None or self.pedido_selecionado.status == "retirado":
            return
        self.itens_selecionados_entrega = set(range(len(self.pedido_selecionado.itens)))
        self._renderizar_lista_itens()

    def _ao_selecionar_na_fila(self, _evento: tk.Event) -> None:
        selecao = self.lista_fila_compras.curselection()
        if not selecao:
            return
        reg = self.registros_pedidos[selecao[0]]
        self.campo_busca.delete(0, tk.END)
        self.campo_busca.insert(0, reg["codigo_retirada"])
        self._carregar_registro_na_tela(reg)

    def confirmar_entrega(self) -> None:
        if self.pedido_selecionado is None or self.registro_atual is None:
            self.buscar_pedido()
            if self.pedido_selecionado is None or self.registro_atual is None:
                return

        if not self.itens_selecionados_entrega:
            self.mostrar_erro("Marque pelo menos um item da compra para entregar ao cliente.")
            return

        if len(self.itens_selecionados_entrega) < len(self.pedido_selecionado.itens):
            prosseguir = messagebox.askyesno(
                "Entrega Parcial",
                f"Apenas {len(self.itens_selecionados_entrega)} de {len(self.pedido_selecionado.itens)} "
                f"item(ns) foram marcados.\nDeseja confirmar a baixa e entrega agora?",
            )
            if not prosseguir:
                return

        codigo_informado = (
            self.campo_busca.get().strip() or self.pedido_selecionado.codigo_retirada
        )
        if codigo_informado.upper() != self.pedido_selecionado.codigo_retirada.upper():
            codigo_informado = self.pedido_selecionado.codigo_retirada

        try:
            self.caixa.confirmar_retirada(self.pedido_selecionado, codigo_informado)

            for reg in self.registros_pedidos:
                if reg["codigo_retirada"] == self.pedido_selecionado.codigo_retirada:
                    reg["status"] = self.pedido_selecionado.status
            with open(ARQUIVO_SINCRONIZACAO, "w", encoding="utf-8") as arq:
                json.dump(self.registros_pedidos, arq, ensure_ascii=False, indent=2)

            itens_entregues = "\n".join(
                f"• [{self.pedido_selecionado.itens[i][0].id_item:02d}] "
                f"{self.pedido_selecionado.itens[i][1]}x {self.pedido_selecionado.itens[i][0].nome}"
                for i in sorted(self.itens_selecionados_entrega)
            )

            self.atualizar_fila_sessao(preservar_selecao=True)
            self._carregar_registro_na_tela(self.registro_atual)
            self.campo_busca.delete(0, tk.END)

            self.rotulo_status.config(
                text=f"Entrega confirmada para {self.pedido_selecionado.usuario.gerar_codigo_identificacao()}!",
                fg="#006600",
            )
            messagebox.showinfo(
                "Retirada Liberada — Caixa RU",
                f"Refeição entregue com sucesso!\n\n"
                f"Cliente: {self.pedido_selecionado.usuario.nome}\n"
                f"Vínculo: {self.pedido_selecionado.usuario.gerar_codigo_identificacao()}\n"
                f"Código da Compra: {self.pedido_selecionado.codigo_retirada}\n\n"
                f"Produtos Entregues:\n{itens_entregues}",
            )
        except ValueError as erro:
            self.mostrar_erro(str(erro))

    def mostrar_erro(self, mensagem: str) -> None:
        self.rotulo_status.config(text=mensagem, fg="#CC0000")
        messagebox.showerror("Atenção — Caixa RU UTFPR", mensagem)


if __name__ == "__main__":
    TelaCaixaRU().mainloop()