# Gerador de Redações com Multiagentes e LangGraph

## Sobre o projeto

Este projeto implementa um sistema de geração de redações automatizado, utilizando a arquitetura de multiagentes orquestrados pelo LangGraph. O fluxo de trabalho é dividido em etapas especializadas para garantir a qualidade e a coerência do texto final.

![Demonstração do projeto rodando no Gradio](demo.gif)

## Como funciona (Arquitetura de Agentes)

O sistema conta com um fluxo sequencial e colaborativo entre quatro agentes principais:

1. **Planejador:** Define a estrutura e os tópicos centrais da redação.
2. **Pesquisador:** Busca informações relevantes e fontes confiáveis na internet para embasar o conteúdo.
3. **Esboçador:** Redige o rascunho inicial do texto com base no plano e nas pesquisas coletadas.
4. **Revisor:** Analisa o conteúdo gerado, fornecendo críticas e sugerindo melhorias para o refinamento do texto.

## Tecnologias utilizadas

- **LangGraph:** Para a orquestração do fluxo de agentes e o gerenciamento do estado (state machine).
- **Gradio:** Interface visual para interação do usuário.
- **Gemini 2.5 Flash:** Modelo de linguagem para processamento e geração de conteúdo.
- **Pydantic:** Para estruturação dos dados e saídas dos agentes.

## Para rodar o projeto

1. Crie um arquivo `.env` na pasta do projeto com suas chaves:

   ```env
   GOOGLE_API_KEY=sua_chave_google
   TAVILY_API_KEY=sua_chave_tavily
   ```

2. Instale as bibliotecas:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Execute a aplicação:

   ```bash
   python app.py
   ```

4. Abra no navegador o endereço local exibido pelo Gradio no terminal.
