# Sistema Digital do Restaurante Universitário (UTFPR)

Projeto acadêmico em Python para modelar um sistema de pedidos, pagamento e retirada no Restaurante Universitário (RU) da UTFPR. A proposta é reduzir filas e o uso de fichas impressas por meio de terminais digitais separados para o autoatendimento do usuário e para a conferência operacional do caixa.

> **Protótipo acadêmico:** este projeto demonstra conceitos de Programação Orientada a Objetos (POO) aplicados a uma arquitetura em camadas (`back_end` e `interfece_grafica`). Não se conecta a instituições bancárias, PIX ou operadoras de cartão reais.

---
## 1. Definição do Trio 

- Membros: Érika Fernanda Santos de Souza, Emilly de Oliveira Siqueira e Tarsila Paiva Pimentel

## Proposta e Funcionamento

O sistema permite a identificação de **Alunos** (RA com 7 dígitos), **Servidores** (ID funcional com 8 dígitos) e **Público Externo** (código de cadastro). O fluxo opera em dois ambientes distintos:

1. **Terminal do Usuário (Autoatendimento / Tablet):** O cliente informa seus dados cadastrais, escolhe os itens do cardápio e realiza o pagamento via **Dinheiro em espécie**, **PIX**, **Cartão de Débito** ou **Cartão de Crédito**.
2. **Terminal do Caixa RU (Balcão / PC):** Sincronizado automaticamente a cada 15 segundos via arquivo `pedidos_sessao.json`, permite ao operador localizar a compra pelo **Nome** ou **RA / ID / Código Externo** do cliente, conferir os produtos adquiridos e confirmar a entrega total ou parcial dos itens.

---

## Divisão das Classes (`back_end`)

1. **Usuários (`usuarios.py`)** — `Usuario` é a classe abstrata base com encapsulamento privado dos atributos e validações cadastrais. `Aluno`, `Servidor` e `Externo` herdam dela e implementam suas próprias regras de identificação. *(Nota: A antiga `CarteiraDigital` foi removida do escopo do projeto para simplificar o fluxo operacional do RU).*
2. **Cardápio, Itens e Pedidos (`pedidos.py`)** — `Cardapio` agrupa objetos independentes `ItemCardapio`. `Pedido` reúne os itens escolhidos, calcula o valor total, gera o código interno vinculado ao usuário e controla o status do atendimento.
3. **Caixa e Pagamentos (`caixa.py`)** — `CaixaRU` valida o pagamento conforme o `MetodoPagamento` selecionado, calcula troco para pagamentos em espécie e autoriza a baixa na retirada.

---

## Conceitos de POO Aplicados

- **Herança e Abstração:** `Aluno`, `Servidor` e `Externo` especializam a classe abstrata `Usuario`, que define o contrato `@abstractmethod gerar_codigo_identificacao()`.
- **Encapsulamento:** Atributos internos protegidos com `@property` e validações de integridade nas classes de domínio.
- **Agregação:** `Cardapio` e `Pedido` mantêm referências a objetos `ItemCardapio`, que existem de forma independente.
- **Associação:** Um `Usuario` mantém o histórico de seus `Pedido`, e cada `Pedido` possui referência direta ao `Usuario` que o originou.
- **Dependência:** `CaixaRU` utiliza instâncias de `Pedido` e `MetodoPagamento` para processar pagamentos e validar retiradas, enquanto a camada visual (`interfece_grafica`) consome o `back_end` sem duplicar regras de negócio.

---

## Estrutura do Projeto

```text
projeto-POCO-4A/
├── README.md
├── Doxyfile
├── LICENSE
├── pedidos_sessao.json          # Gerado automaticamente para sincronizar Usuário e Caixa
├── back_end/
│   ├── main.py                  # Demonstração em linha de comando (CLI)
│   ├── usuarios.py              # Hierarquia Usuario, Aluno, Servidor e Externo
│   ├── pedidos.py               # Cardapio, ItemCardapio, Pedido e MetodoPagamento
│   └── caixa.py                 # Regras financeiras e validação de retirada (CaixaRU)
└── interfece_grafica/
    ├── UTFPR-Logo.png           # Identidade visual institucional
    ├── interface_usuario.py     # Tela exclusiva de autoatendimento e compra (Usuário)
    ├── interface_caixa.py       # Tela exclusiva de conferência e entrega (Caixa RU)
    └── main_gui.py              # Lançador simultâneo das duas janelas para testes locais
```

---

## Como Executar

Requer **Python 3.10 ou superior** (utiliza apenas bibliotecas nativas da linguagem, como `tkinter`, `json` e `subprocess`, sem necessidade de instalar pacotes externos).
- Clonar o código na sua máquina:
   Link do repositório: https://github.com/pimentelt/projeto-POCO-4A.git
   
### 1. Executar a Interface Gráfica Completa (Duas telas simultâneas)
Para testar o fluxo completo no mesmo computador (abre a janela do Usuário e a do Caixa RU lado a lado):

```bash
python interfece_grafica/main_gui.py
```

### 2. Executar cada Terminal Separadamente (Uso em aparelhos distintos)
* **Terminal do Usuário (Big Tablet / Totem):**
  ```bash
  python interfece_grafica/interface_usuario.py
  ```
* **Terminal do Caixa RU (Computador do Balcão):**
  ```bash
  python interfece_grafica/interface_caixa.py
  ```

### 3. Executar a Demonstração em Terminal (Back-end puro)
```bash
python back_end/main.py
```

---

## Documentação do Código

Todas as classes e métodos seguem o padrão de comentários **Doxygen** (`@file`, `@brief`, `@details`). Para gerar a documentação HTML na pasta `docs/html`:

```bash
doxygen Doxyfile
```

---

## Evolução do Projeto (Concluído)

- [x] Modelagem das classes de domínio com encapsulamento e validações de RA (7 dígitos) e ID de Servidor (8 dígitos).
- [x] Remoção da `CarteiraDigital` e implementação da classe `Cardapio`.
- [x] Implementação da interface gráfica responsiva em `Tkinter` com separação entre **Área do Usuário** e **Área do Caixa RU**.
- [x] Separação das opções de pagamento em **Dinheiro em espécie**, **PIX**, **Cartão de Débito** e **Cartão de Crédito**.
- [x] Sincronização entre terminais via JSON com suporte a entrega total ou parcial de itens no Caixa.