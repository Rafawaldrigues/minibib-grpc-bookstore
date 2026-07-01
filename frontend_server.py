import grpc
from concurrent import futures
import sys
import minibib_pb2
import minibib_pb2_grpc

class FrontEndService(minibib_pb2_grpc.FrontEndServicer):
    def __init__(self, catalogo_host, pedidos_host):
        self.cat_stub = minibib_pb2_grpc.CatalogoStub(grpc.insecure_channel(catalogo_host))
        self.ped_stub = minibib_pb2_grpc.PedidosStub(grpc.insecure_channel(pedidos_host))

    def Search(self, request, context):
        res = self.cat_stub.Query(minibib_pb2.QueryRequest(topic=request.topic))
        return minibib_pb2.SearchResponse(item_numbers=[b.item_number for b in res.books])

    def Lookup(self, request, context):
        res = self.cat_stub.Query(minibib_pb2.QueryRequest(item_number=request.item_number))
        if res.books:
            b = res.books[0]
            return minibib_pb2.LookupResponse(name=b.name, topic=b.topic, stock=b.stock)
        return minibib_pb2.LookupResponse()

    def Buy(self, request, context):
        return self.ped_stub.Buy(request)

def serve(cat_host, ped_host):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    minibib_pb2_grpc.add_FrontEndServicer_to_server(FrontEndService(cat_host, ped_host), server)
    server.add_insecure_port('[::]:50053')
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    cat = sys.argv[1] if len(sys.argv) > 1 else 'localhost:50051'
    ped = sys.argv[2] if len(sys.argv) > 2 else 'localhost:50052'
    serve(cat, ped)