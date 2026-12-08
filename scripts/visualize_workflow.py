
from app.workflows.graph import build_workflow


def main():

    graph = build_workflow()

    print(graph.get_graph().draw_mermaid())


if __name__ == "__main__":
    main()
