"""@file interface_caixa.py
@brief Interface gráfica exclusiva do operador do Caixa do RU (UTFPR).
@details Lê compras do arquivo JSON ('pedidos_sessao.json'), busca por
         Nome ou RA/ID/Código Externo, permite entrega parcial ou total por item
         e atualiza o status no JSON e no CaixaRU.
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

ARQUIVO_JSON = os.path.join(RAIZ_PROJETO, "pedidos_sessao.json")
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
        self.after(INTERVALO_ATUALIZACAO_MS, self._executar_atualizacao_automatica)

    def _executar_atualizacao_automatica(self) -> None:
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

        # 1. BUSCA POR NOME OU RA / ID / CÓDIGO EXTERNO
        quadro_leitura = tk.LabelFrame(
            container,
            text=" 1. Buscar Compra por RA / ID / Código Externo ou Nome ",
            font=("Arial", 10, "bold"),
            padx=12,
            pady=10,
        )
        quadro_leitura.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        quadro_leitura.columnconfigure(1, weight=1)

        tk.Label(
            quadro_leitura,
            text="RA / ID / Código ou Nome:",
            font=("Arial", 9, "bold"),
        ).grid(row=0, column=0, sticky="w", pady=4)

        self.campo_busca = tk.Entry(quadro_leitura, font=("Arial", 11))
        self.campo_busca.grid(row=0, column=1, sticky="ew", padx=8, pady=4)
        self.campo_busca.bind("<Return>", lambda _e: self.buscar_pedido())
        self.campo_busca.focus()

        self.botao_ler = tk.Button(
            quadro_leitura,
            text="Buscar Pedido",
            bg="#FFCC00",
            fg="#111111",
            font=("Arial", 9, "bold"),
            padx=12,
            command=self.buscar_pedido,
        )
        self.botao_ler.grid(row=0, column=2, sticky="e", pady=4)

        # 2. DADOS DO USUÁRIO E SELEÇÃO DE ITENS PARA ENTREGA
        quadro_conferencia = tk.LabelFrame(
            container,
            text=" 2. Dados do Usuário e Seleção de Itens para Entrega ",
            font=("Arial", 10, "bold"),
            padx=12,
            pady=10,
        )
        quadro_conferencia.grid(row=1, column=0, sticky="nsew", pady=(0, 8))
        quadro_conferencia.columnconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)

        self.rotulo_vinculo = tk.Label(
            quadro_conferencia,
            text="Selecione um pedido na lista abaixo ou busque pelo RA / ID / Nome...",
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
            text="Selecionar Pendentes",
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

        # 3. FILA DE COMPRAS REGISTRADAS NO JSON
        quadro_fila = tk.LabelFrame(
            container,
            text=" 3. Compras Registradas (Atualiza a cada 15s — Clique para conferir) ",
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
            text="Caixa pronto (JSON sincronizado a cada 15s). Busque pelo Nome ou RA / ID / Código.",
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

    def _rotulo_tipo_identificador(self, perfil: str) -> str:
        if perfil == "Aluno":
            return "RA"
        if perfil == "Servidor":
            return "ID Servidor"
        return "Código Externo"

    def _reconstruir_pedido_backend(self, registro: dict) -> Pedido:
        """@brief Reconstrói o objeto Pedido do back_end sem gerar conflito de status."""
        perfil = registro["perfil"]
        nome = registro["nome_usuario"]
        email = registro["email"]
        ident = registro["ra_id_codigo"]

        usuario: Usuario
        if perfil == "Aluno":
            usuario = Aluno(nome, email, ident)
        elif perfil == "Servidor":
            usuario = Servidor(nome, email, ident)
        else:
            usuario = Externo(nome, email, ident)

        pedido = Pedido(int(registro["id_pedido"]), usuario)
        for item_dict in registro.get("itens", []):
            item_obj = ItemCardapio(
                int(item_dict["id_item"]),
                item_dict["nome"],
                float(item_dict["preco"]),
            )
            pedido.adicionar_item(item_obj, int(item_dict["quantidade"]))

        pedido._codigo_retirada = registro["codigo_interno"]
        pedido.registrar_pagamento(MetodoPagamento.PIX)

        if registro["status"] == "retirado":
            pedido.status = "retirado"

        return pedido

    def _salvar_todos_registros_json(self) -> None:
        """@brief Grava a lista atualizada de compras e retiradas no arquivo JSON."""
        with open(ARQUIVO_JSON, mode="w", encoding="utf-8") as arq:
            json.dump(self.registros_pedidos, arq, ensure_ascii=False, indent=2)

    def atualizar_fila_sessao(self, preservar_selecao: bool = False) -> None:
        """@brief Carrega as compras do arquivo JSON."""
        id_selecionado_antes = None
        if preservar_selecao:
            selecao_atual = self.lista_fila_compras.curselection()
            if selecao_atual and selecao_atual[0] < len(self.registros_pedidos):
                id_selecionado_antes = self.registros_pedidos[selecao_atual[0]].get("id_pedido")

        self.registros_pedidos = []
        if os.path.exists(ARQUIVO_JSON):
            try:
                with open(ARQUIVO_JSON, mode="r", encoding="utf-8") as arq:
                    dados = json.load(arq)
                    self.registros_pedidos = dados if isinstance(dados, list) else []
            except (OSError, json.JSONDecodeError):
                self.registros_pedidos = []

        self.lista_fila_compras.delete(0, tk.END)
        indice_para_restaurar = None

        for idx, reg in enumerate(self.registros_pedidos):
            status_fmt = reg["status"].replace("_", " ").upper()
            tipo_id = self._rotulo_tipo_identificador(reg["perfil"])
            self.lista_fila_compras.insert(
                tk.END,
                f"#{int(reg['id_pedido']):02d} | {reg['nome_usuario']} "
                f"({tipo_id}: {reg['ra_id_codigo']}) | "
                f"R$ {float(reg['valor_total']):.2f} [{status_fmt}]",
            )
            if id_selecionado_antes is not None and reg.get("id_pedido") == id_selecionado_antes:
                indice_para_restaurar = idx

        if indice_para_restaurar is not None:
            self.lista_fila_compras.selection_set(indice_para_restaurar)

    def buscar_pedido(self) -> None:
        """@brief Busca a compra pelo RA / ID / Código Externo ou pelo Nome do usuário."""
        self.atualizar_fila_sessao(preservar_selecao=True)
        termo = self.campo_busca.get().strip().lower()
        if not termo:
            self.mostrar_erro("Digite o RA / ID / Código Externo ou o Nome do usuário.")
            return

        encontrado: dict | None = None
        for reg in reversed(self.registros_pedidos):
            ra_id = str(reg["ra_id_codigo"]).strip().lower()
            nome = str(reg["nome_usuario"]).strip().lower()
            cod_interno = str(reg["codigo_interno"]).strip().lower()

            if termo == ra_id or termo in nome or termo == cod_interno:
                encontrado = reg
                break

        if encontrado is None:
            self.mostrar_erro(
                f"Nenhuma compra encontrada para '{self.campo_busca.get().strip()}'."
            )
            return

        self._carregar_registro_na_tela(encontrado)
        tipo_id = self._rotulo_tipo_identificador(encontrado["perfil"])
        self.rotulo_status.config(
            text=f"Pedido carregado: {encontrado['nome_usuario']} ({tipo_id}: {encontrado['ra_id_codigo']}).",
            fg="#006600",
        )

    def _carregar_registro_na_tela(self, registro: dict) -> None:
        self.registro_atual = registro
        self.pedido_selecionado = self._reconstruir_pedido_backend(registro)

        # Seleciona automaticamente apenas os itens que ainda NÃO foram entregues
        itens_json = registro.get("itens", [])
        self.itens_selecionados_entrega = {
            idx
            for idx, item_info in enumerate(itens_json)
            if not item_info.get("entregue", registro["status"] == "retirado")
        }

        tipo_id = self._rotulo_tipo_identificador(registro["perfil"])
        status_fmt = registro["status"].replace("_", " ").upper()
        self.rotulo_vinculo.config(
            text=(
                f"Usuário: {registro['nome_usuario']}  |  "
                f"{tipo_id}: {registro['ra_id_codigo']}  |  Perfil: {registro['perfil']}\n"
                f"Total: R$ {self.pedido_selecionado.valor_total:.2f}  |  Status: {status_fmt}"
            ),
            fg="#0D47A1",
        )
        self._renderizar_lista_itens()

    def _renderizar_lista_itens(self) -> None:
        self.lista_itens_entrega.delete(0, tk.END)
        if self.pedido_selecionado is None or self.registro_atual is None:
            return

        itens_json = self.registro_atual.get("itens", [])
        for idx, (item, qtd) in enumerate(self.pedido_selecionado.itens):
            ja_entregue = (
                itens_json[idx].get("entregue", self.registro_atual["status"] == "retirado")
                if idx < len(itens_json)
                else False
            )

            if ja_entregue:
                marcador = "[ENTREGUE]"
            else:
                marcador = "[✔]" if idx in self.itens_selecionados_entrega else "[   ]"

            subtotal = item.preco * qtd
            self.lista_itens_entrega.insert(
                tk.END,
                f"{marcador}  [{item.id_item:02d}] {qtd}x {item.nome} — R$ {subtotal:.2f}",
            )

    def alternar_selecao_item(self) -> None:
        if self.pedido_selecionado is None or self.registro_atual is None:
            return

        selecao = self.lista_itens_entrega.curselection()
        if not selecao:
            self.mostrar_erro("Selecione um produto na lista para marcar ou desmarcar.")
            return

        idx = selecao[0]
        itens_json = self.registro_atual.get("itens", [])
        ja_entregue = (
            itens_json[idx].get("entregue", self.registro_atual["status"] == "retirado")
            if idx < len(itens_json)
            else False
        )

        if ja_entregue:
            self.mostrar_erro("Este item já foi entregue anteriormente ao cliente.")
            return

        if idx in self.itens_selecionados_entrega:
            self.itens_selecionados_entrega.remove(idx)
        else:
            self.itens_selecionados_entrega.add(idx)

        self._renderizar_lista_itens()
        self.lista_itens_entrega.selection_set(idx)

    def selecionar_todos_itens(self) -> None:
        if self.pedido_selecionado is None or self.registro_atual is None:
            return
        itens_json = self.registro_atual.get("itens", [])
        self.itens_selecionados_entrega = {
            idx
            for idx, item_info in enumerate(itens_json)
            if not item_info.get("entregue", self.registro_atual["status"] == "retirado")
        }
        self._renderizar_lista_itens()

    def _ao_selecionar_na_fila(self, _evento: tk.Event) -> None:
        selecao = self.lista_fila_compras.curselection()
        if not selecao:
            return
        reg = self.registros_pedidos[selecao[0]]
        self.campo_busca.delete(0, tk.END)
        self.campo_busca.insert(0, str(reg["ra_id_codigo"]))
        self._carregar_registro_na_tela(reg)

    def confirmar_entrega(self) -> None:
        if self.pedido_selecionado is None or self.registro_atual is None:
            self.buscar_pedido()
            if self.pedido_selecionado is None or self.registro_atual is None:
                return

        if self.registro_atual["status"] == "retirado":
            self.mostrar_erro("Todos os itens deste pedido já foram entregues.")
            return

        if not self.itens_selecionados_entrega:
            self.mostrar_erro("Marque pelo menos um item pendente para entregar ao cliente.")
            return

        itens_json = self.registro_atual.get("itens", [])
        pendentes_antes = [
            idx
            for idx, item_info in enumerate(itens_json)
            if not item_info.get("entregue", False)
        ]

        if len(self.itens_selecionados_entrega) < len(pendentes_antes):
            prosseguir = messagebox.askyesno(
                "Entrega Parcial",
                f"Você selecionou {len(self.itens_selecionados_entrega)} de {len(pendentes_antes)} "
                f"item(ns) pendente(s).\nOs demais itens continuarão disponíveis para retirada depois.\n\n"
                f"Deseja confirmar a entrega parcial agora?",
            )
            if not prosseguir:
                return

        try:
            # Marca apenas os itens selecionados como entregues
            for idx in self.itens_selecionados_entrega:
                if idx < len(itens_json):
                    itens_json[idx]["entregue"] = True

            # Verifica se ainda restam itens pendentes neste pedido
            todos_entregues = all(item_info.get("entregue", False) for item_info in itens_json)

            if todos_entregues:
                self.caixa.confirmar_retirada(
                    self.pedido_selecionado, self.pedido_selecionado.codigo_retirada
                )
                novo_status = "retirado"
            else:
                novo_status = "retirada_parcial"

            for reg in self.registros_pedidos:
                if reg["id_pedido"] == self.registro_atual["id_pedido"]:
                    reg["itens"] = itens_json
                    reg["status"] = novo_status
                    self.registro_atual = reg

            self._salvar_todos_registros_json()

            tipo_id = self._rotulo_tipo_identificador(self.registro_atual["perfil"])
            itens_entregues = "\n".join(
                f"• {self.pedido_selecionado.itens[i][1]}x {self.pedido_selecionado.itens[i][0].nome}"
                for i in sorted(self.itens_selecionados_entrega)
            )

            self.atualizar_fila_sessao(preservar_selecao=True)
            self._carregar_registro_na_tela(self.registro_atual)
            self.campo_busca.delete(0, tk.END)

            self.rotulo_status.config(
                text=f"Entrega registrada para {self.registro_atual['nome_usuario']} "
                     f"({tipo_id}: {self.registro_atual['ra_id_codigo']}) — Status: {novo_status.replace('_', ' ').upper()}.",
                fg="#006600",
            )
            messagebox.showinfo(
                "Entrega Confirmada — Caixa RU",
                f"Itens liberados com sucesso!\n\n"
                f"Usuário: {self.registro_atual['nome_usuario']}\n"
                f"{tipo_id}: {self.registro_atual['ra_id_codigo']}\n"
                f"Status do Pedido: {novo_status.replace('_', ' ').upper()}\n\n"
                f"Produtos Entregues Agora:\n{itens_entregues}",
            )
        except ValueError as erro:
            self.mostrar_erro(str(erro))

    def mostrar_erro(self, mensagem: str) -> None:
        self.rotulo_status.config(text=mensagem, fg="#CC0000")
        messagebox.showerror("Atenção — Caixa RU UTFPR", mensagem)


if __name__ == "__main__":
    TelaCaixaRU().mainloop()