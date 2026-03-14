# 🏘️ nao-mintadas — Análise de Propriedades por Cidade no Upland

Ferramenta desenvolvida em Python para mapeamento completo de propriedades de uma cidade no [Upland](https://upland.me), plataforma de metaverso baseada em blockchain. Desenvolvida para apoiar decisões estratégicas em pré-lançamentos e lançamentos de novas cidades no jogo.

---

## 📌 Sobre o Projeto

A ferramenta consulta as APIs pública e privada do jogo para obter todas as propriedades de uma cidade selecionada pelo usuário, processa os dados e gera uma planilha Excel com três abas complementares — fornecendo uma visão completa do mercado imobiliário virtual daquela cidade.

---

## ⚙️ Funcionalidades

- **Seleção de cidade configurável** — o usuário define a cidade a ser analisada antes da execução
- **Consulta às APIs pública e privada do Upland** — obtendo dados completos de todas as propriedades da cidade
- **Geração de planilha Excel** com três abas:

### Aba 1 — Resumo por Bairro e Rua
  - Contagem total de propriedades por bairro
  - Contagem total de propriedades por rua

### Aba 2 — Listagem de Propriedades
  - Endereço completo de cada propriedade
  - Bairro correspondente
  - Status da propriedade:
    - `unminted` — ainda não mintada, disponível para mint
    - `for sale` — mintada e à venda no mercado secundário
    - `owner` — mintada e com proprietário (não está à venda)

### Aba 3 — Relação Preço/Tamanho por Bairro
  - Cálculo da relação preço (UPX) por unidade de área (up²) para cada bairro
  - Exemplo: `866 UPX/up²`
  - Permite comparar o custo por metro quadrado virtual entre bairros da cidade

---

## 🛠️ Tecnologias Utilizadas

| Tecnologia | Uso |
|---|---|
| Python | Linguagem principal |
| Requests / aiohttp | Consulta às APIs pública e privada do jogo |
| openpyxl / pandas | Geração e formatação da planilha Excel |
| python-dotenv | Gerenciamento seguro de credenciais |

---

## 📁 Estrutura do Projeto

```
nao-mintadas/
├── script_com_autenticacao.py  # Script principal
├── token_autenticacao.py       # Gerenciamento de autenticação (não incluído)
├── cidades.json                # Lista de cidades disponíveis para consulta
└── requirements.txt            # Dependências do projeto
```

> ⚠️ O arquivo `token_autenticacao.py` está incluído no repositório com um placeholder no lugar das credenciais. Substitua `"meu token de autenticação aqui"` pelo seu token de acesso do Upland antes de executar.

---

## 🚀 Como Executar

**Pré-requisitos:**
- Python 3.x
- Credenciais de autenticação do Upland
- Compatível com Linux e Windows

**Instalação:**

```bash
pip install -r requirements.txt
```

**Execução:**

```bash
python script_com_autenticacao.py
```

Ao executar, selecione a cidade desejada. A planilha será gerada automaticamente na pasta do projeto.

---

## 💡 Caso de Uso

Ideal para uso durante **pré-lançamentos e lançamentos de novas cidades** no Upland, permitindo:
- Identificar rapidamente quais propriedades ainda estão disponíveis para mint
- Comparar o custo por área entre bairros para orientar decisões de compra
- Mapear a distribuição de propriedades por rua e bairro antes de competidores

---

## 🤝 Desenvolvimento

Projeto desenvolvido de forma autônoma, com auxílio de ferramentas de Inteligência Artificial (Claude — Anthropic) como suporte ao desenvolvimento. Todas as decisões de arquitetura, configuração, testes e manutenção foram conduzidas pelo autor.

---

*Autor: Alexandre Toro Batista — São Paulo, SP*
*Iniciado em 2026*
