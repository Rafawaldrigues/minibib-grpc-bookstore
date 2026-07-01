import grpc
from concurrent import futures
import sys
import minibib_pb2
import minibib_pb2_grpc


class PedidosService(minibib_pb2_grpc.PedidosServicer):
    def __init__(self, catalogo_host):
        channel = grpc.insecure_channel(catalogo_host)
        self.catalogo_stub = minibib_pb2_grpc.CatalogoStub(channel)

    def Buy(self, request, context):
        """
        Delegates the entire check-and-decrement to CatalogoService.BuyAtomic,
        which holds a single lock for both operations.

        Previously, Buy() called Query() then Update() as two separate RPCs.
        That left a window between the stock check and the decrement where a
        concurrent buyer could observe the same stock value, allowing two clients
        to purchase the last copy simultaneously (classic check-then-act race).
        """
        return self.catalogo_stub.BuyAtomic(
            minibib_pb2.BuyRequest(item_number=request.item_number)
        )


def serve(catalogo_host):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    minibib_pb2_grpc.add_PedidosServicer_to_server(PedidosService(catalogo_host), server)
    server.add_insecure_port('[::]:50052')
    server.start()
    server.wait_for_termination()


if __name__ == '__main__':
    host = sys.argv[1] if len(sys.argv) > 1 else 'localhost:50051'
    serve(host)
