# Bibliotecas do LangGraph
from langgraph.graph import StateGraph, END
from typing import TypedDict, Annotated, List
import operator
import os
import sqlite3

# Carregamento das variáveis de ambiente
from dotenv import load_dotenv
from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, StateGraph
from pydantic import BaseModel
from tavily import TavilyClient
from typing import Annotated, TypedDict


# Carrega as variáveis do arquivo .env
load_dotenv()

# Define as variáveis de ambiente
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# Valida as chaves antes de iniciar o aplicativo
if not GOOGLE_API_KEY:
    raise EnvironmentError("GOOGLE_API_KEY não definida.")

if not TAVILY_API_KEY:
    raise EnvironmentError("TAVILY_API_KEY não definida.")

# Disponibiliza as chaves para as integrações do LangChain
os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY
os.environ["TAVILY_API_KEY"] = TAVILY_API_KEY


# Prompt para criar o plano da redação
PLAN_PROMPT = """Você é um escritor especialista com a tarefa de criar um esboço de alto nível para uma redação.
Escreva esse esboço para o tópico fornecido pelo usuário. Apresente um plano da redação junto com quaisquer notas
ou instruções relevantes para as seções."""

# Prompt do escritor
WRITER_PROMPT = """Você é um assistente de redação com a tarefa de escrever excelentes redações de 5 parágrafos.
Gere a melhor redação possível para a solicitação do usuário e o esboço inicial.
Se o usuário fornecer críticas, responda com uma versão revisada das suas tentativas anteriores.
Utilize todas as informações abaixo conforme necessário:

------------

{content}"""

# Prompt da reflexão
REFLECTION_PROMPT = """Você é um professor corrigindo uma redação submetida.
Gere uma crítica e recomendações para a submissão do usuário.
Forneça recomendações detalhadas, incluindo pedidos sobre extensão, profundidade, estilo, etc."""

# Prompt para pesquisar antes da escrita
RESEARCH_PLAN_PROMPT = """Você é um pesquisador encarregado de fornecer informações que podem
ser usadas ao escrever a seguinte redação. Gere uma lista de consultas de pesquisa que
recolham quaisquer informações relevantes. Gere no máximo 3 consultas."""

# Prompt para pesquisar durante a revisão
RESEARCH_CRITIQUE_PROMPT = """Você é um pesquisador encarregado de fornecer informações que podem
ser usadas ao fazer quaisquer revisões solicitadas. Gere uma lista de consultas de pesquisa que
recolham quaisquer informações relevantes. Gere no máximo 3 consultas."""


# Define o estado do agente
class AgentState(TypedDict):
    task: str
    plan: str
    draft: str
    critique: str
    content: list[str]
    revision_number: int
    max_revisions: int


# Define o formato das consultas
class Queries(BaseModel):
    queries: list[str]


# Inicializa o modelo
model = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0,
)

# Inicializa o cliente Tavily
tavily_client = TavilyClient(api_key=TAVILY_API_KEY)


# Definição dos nós do LangGraph
def plan_node(state: AgentState):
    messages = [
        SystemMessage(content=PLAN_PROMPT),
        HumanMessage(content=state["task"]),
    ]

    response = model.invoke(messages)

    return {
        "plan": response.content,
    }


def research_plan_node(state: AgentState):
    queries = model.with_structured_output(Queries).invoke([
        SystemMessage(content=RESEARCH_PLAN_PROMPT),
        HumanMessage(content=state["task"]),
    ])

    content = state["content"] or []

    for query in queries.queries:
        response = tavily_client.search(
            query=query,
            max_results=2,
        )

        # Adiciona o conteúdo encontrado à pesquisa
        for result in response["results"]:
            content.append(result["content"])

    return {
        "content": content,
    }


def generation_node(state: AgentState):
    content = "\n\n".join(state["content"] or [])

    user_message = HumanMessage(
        content=(
            f"{state['task']}\n\n"
            f"Here is my plan:\n\n"
            f"{state['plan']}"
        )
    )

    messages = [
        SystemMessage(
            content=WRITER_PROMPT.format(content=content)
        ),
        user_message,
    ]

    response = model.invoke(messages)

    return {
        "draft": response.content,
        # Incrementa o número da revisão
        "revision_number": state.get("revision_number", 1) + 1,
    }


def reflection_node(state: AgentState):
    messages = [
        SystemMessage(content=REFLECTION_PROMPT),
        HumanMessage(content=state["draft"]),
    ]

    response = model.invoke(messages)

    return {
        "critique": response.content,
    }


def research_critique_node(state: AgentState):
    queries = model.with_structured_output(Queries).invoke([
        SystemMessage(content=RESEARCH_CRITIQUE_PROMPT),
        HumanMessage(content=state["critique"]),
    ])

    content = state["content"] or []

    for query in queries.queries:
        response = tavily_client.search(
            query=query,
            max_results=2,
        )

        # Acrescenta os novos resultados ao conteúdo existente
        for result in response["results"]:
            content.append(result["content"])

    return {
        "content": content,
    }


# Decide quando continuar ou finalizar
def should_continue(state: AgentState):
    if state["revision_number"] > state["max_revisions"]:
        return END

    return "reflect"


# Construção do grafo
# Cria a memória persistente
connection = sqlite3.connect(
    "checkpoints.db",
    check_same_thread=False,
)

memory = SqliteSaver(connection)

builder = StateGraph(AgentState)

# Adiciona os nós ao grafo
builder.add_node("planner", plan_node)
builder.add_node("generate", generation_node)
builder.add_node("reflect", reflection_node)
builder.add_node("research_plan", research_plan_node)
builder.add_node("research_critique", research_critique_node)

# Define o ponto de entrada
builder.set_entry_point("planner")

# Define o fluxo após a geração
builder.add_conditional_edges(
    "generate",
    should_continue,
    {
        END: END,
        "reflect": "reflect",
    },
)

builder.add_edge("planner", "research_plan")
builder.add_edge("research_plan", "generate")
builder.add_edge("reflect", "research_critique")
builder.add_edge("research_critique", "generate")

graph = builder.compile(checkpointer=memory)

# Exemplo de como rodar o grafo
# thread = {"configurable": {"thread_id": "1"}}
# for s in graph.stream({
#     "task": "Qual é a diferença entre o langchain e langsmith",
#     "max_revisions": 2,
#     "revision_number": 0,
#     "content": [],
# }, thread):
#     print(s)