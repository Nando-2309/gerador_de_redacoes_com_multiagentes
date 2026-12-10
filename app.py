# Interface web
import gradio as gr
# Importa o grafo definido no backend
from new_backend import graph
# Gera identificadores únicos para cada sessão
import uuid

# Função chamada pela interface para gerar a redação
def generate_essay(topic: str, max_revisions: int):
    # Identificador exclusivo da execução
    thread_id = str(uuid.uuid4())
    thread_config = {"configurable": {"thread_id": thread_id}}

    # Estado inicial enviado ao agente
    initial_state = {
        "task": topic,
        "max_revisions": max_revisions,
        "revision_number": 0,
        "plan": "",
        "draft": "",
        "critique": "",
        "content": []
    }

    # Resultado acumulado exibido na interface
    full_output = ""
    # Executa o grafo passo a passo
    for s in graph.stream(initial_state, thread_config):
        # Obtém a saída do nó executado
        step_output = list(s.values())[0]

        # Adiciona o plano gerado ao resultado
        if 'plan' in step_output:
            full_output += f"### Plano Gerado:\n{step_output['plan']}\n\n"
        # Adiciona os resultados da pesquisa
        elif 'content' in step_output:
            search_content = "\n".join(step_output['content'])
            full_output += f"### Conteúdo de Pesquisa:\n{search_content}\n\n"
        # Adiciona o rascunho gerado
        elif 'draft' in step_output:
            full_output += f"### Rascunho Gerado:\n{step_output['draft']}\n\n"
        # Adiciona a crítica da revisão
        elif 'critique' in step_output:
            full_output += f"### Crítica e Revisão:\n{step_output['critique']}\n\n"

        full_output += "\n\n" + "-" * 20 + "\n\n"
        yield full_output

    yield full_output

    
    def generate_essay(topic: str, max_revisions: int):
        thread_id = str(uuid.uuid4())
        thread_config = {"configurable": {"thread_id": thread_id}}

        initial_state = {
            "task": topic,
            "max_revisions": max_revisions,
            "revision_number": 0,
            "plan": "",
            "draft": "",
            "critique": "",
            "content": []
        }

        full_output = ""
        for s in graph.stream(initial_state, thread_config):
            step_output = list(s.values())[0]

            if 'plan' in step_output:
                full_output += f"### Plano Gerado:\n{step_output['plan']}\n\n"
            elif 'content' in step_output:
                search_content = "\n".join(step_output['content'])
                full_output += f"### Conteúdo de Pesquisa:\n{search_content}\n\n"
            elif 'draft' in step_output:
                full_output += f"### Rascunho Gerado:\n{step_output['draft']}\n\n"
            elif 'critique' in step_output:
                full_output += f"### Crítica e Revisão:\n{step_output['critique']}\n\n"

            full_output += "\n\n" + "-" * 20 + "\n\n"
            yield full_output

        yield full_output
# Monta a interface e define o tema visual
with gr.Blocks(theme=gr.themes.Default(spacing_size="sm", text_size="sm")) as demo:
    # Exibe o título e as instruções da aplicação
    gr.Markdown("# 🤖 Gerador de Redações com Gemini e LangGraph")
    gr.Markdown(
        """
        Digite o tópico da sua redação e o número de revisões.
        "O agente vai planejar, pesquisar, rascunhar e revisar o texto."
        """
    )

    # Organiza os campos de entrada na mesma linha
    with gr.Row():
        # Recebe o tema e a quantidade de revisões
        essay_topic = gr.Textbox(label="Tópico da Redação", placeholder="Ex: A importância da inteligência artificial na educação")
        max_revisions_slider = gr.Slider(minimum=0, maximum=3, step=1, value=1, label="Número Máximo de Revisões")
        generate_button = gr.Button("Gerar Redação", variant="primary")
    
    # Exibe o andamento e o resultado gerado
    output_textbox = gr.Textbox(label="Processo e Redação Final", lines=20, max_lines=40)

    # Chama a função de geração ao clicar no botão
    generate_button.click(
        fn=generate_essay,
        inputs=[essay_topic, max_revisions_slider],
        outputs=output_textbox
    )

# Inicia o servidor quando o arquivo é executado diretamente
if __name__ == "__main__":
    demo.launch(share=False)