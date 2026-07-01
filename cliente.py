import grpc
import minibib_pb2
import minibib_pb2_grpc
import sys
import time

def exibir_menu():
    print("\n" + "="*50)
    print("             LIVRARIA MINIBIB.COM")
    print("="*50)
    print("1. [Search] Listar IDs por Tópico")
    print("2. [Lookup] Ver Detalhes de um Livro")
    print("3. [Buy]    Comprar uma Cópia")
    print("4. [Admin]  Ver Catálogo Completo (Listar Tudo)")
    print("0. Sair")
    print("="*50)
    return input("Selecione uma opção: ")

def run():
    # O cliente precisa do hostname do servidor front-end [cite: 53]
    host = sys.argv[1] if len(sys.argv) > 1 else 'localhost:50053'

    try:
        with grpc.insecure_channel(host) as channel:
            stub = minibib_pb2_grpc.FrontEndStub(channel)
            
            while True:
                opcao = exibir_menu()
                
                if opcao == "1":
                    topico = input("Digite o tópico para busca (ex: computacao, autoajuda): ")
                    inicio = time.time()
                    res = stub.Search(minibib_pb2.SearchRequest(topic=topico))
                    fim = time.time()
                    print(f"\n-> IDs no tópico '{topico}': {res.item_numbers}")
                    print(f"-> Tempo de resposta: {fim - inicio:.4f}s")

                elif opcao == "2":
                    try:
                        item_id = int(input("Digite o número do item: "))
                        inicio = time.time()
                        res = stub.Lookup(minibib_pb2.LookupRequest(item_number=item_id))
                        fim = time.time()
                        if res.name:
                            print(f"\n[DETALHES DO ITEM {item_id}]")
                            print(f"Título:  {res.name}")
                            print(f"Tópico:  {res.topic}")
                            print(f"Estoque: {res.stock} unidades")
                        else:
                            print("\n-> Erro: Item não localizado no catálogo.")
                        print(f"-> Tempo de resposta: {fim - inicio:.4f}s")
                    except ValueError:
                        print("\n-> Erro: Digite um ID numérico válido.")

                elif opcao == "3":
                    try:
                        item_id = int(input("Digite o ID do livro que deseja comprar: "))
                        inicio = time.time()
                        res = stub.Buy(minibib_pb2.BuyRequest(item_number=item_id))
                        fim = time.time()
                        status = "SUCESSO" if res.success else "FALHA"
                        print(f"\n[{status}]: {res.message}")
                        print(f"-> Tempo de resposta: {fim - inicio:.4f}s")
                    except ValueError:
                        print("\n-> Erro: Digite um ID numérico válido.")

                elif opcao == "4":
                    # Busca todos os itens (usando string vazia para trazer tudo)
                    print("\n[INVENTÁRIO COMPLETO]")
                    print(f"{'ID':<6} | {'Título':<25} | {'Tópico':<15} | {'Estoque'}")
                    print("-" * 60)
                    # Note: O FrontEnd chama o Query do Catálogo internamente via Search/Lookup
                    # Para este teste, vamos buscar pelos tópicos conhecidos
                    para_listar = ["computacao", "autoajuda"]
                    for t in para_listar:
                        ids = stub.Search(minibib_pb2.SearchRequest(topic=t))
                        for i in ids.item_numbers:
                            b = stub.Lookup(minibib_pb2.LookupRequest(item_number=i))
                            print(f"{i:<6} | {b.name:<25} | {b.topic:<15} | {b.stock}")

                elif opcao == "0":
                    print("\nEncerrando conexão com Minibib...")
                    break
                else:
                    print("\n-> Opção inválida!")

    except grpc.RpcError as e:
        print(f"\n[ERRO DE CONEXÃO]: O servidor Front-End em {host} está offline.")

if __name__ == '__main__':
    run()