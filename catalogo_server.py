import grpc
from concurrent import futures
import threading
import minibib_pb2
import minibib_pb2_grpc


class CatalogoService(minibib_pb2_grpc.CatalogoServicer):
    def __init__(self):
        self.db = {
            101: {"name": "Sistemas Distribuidos", "topic": "computacao", "stock": 10},
            102: {"name": "Python para Iniciantes", "topic": "computacao", "stock": 5},
            201: {"name": "O Alquimista", "topic": "autoajuda", "stock": 20}
        }
        self.lock = threading.Lock()

    def Query(self, request, context):
        results = []
        with self.lock:
            if request.item_number:
                book = self.db.get(request.item_number)
                if book:
                    results.append(minibib_pb2.Book(item_number=request.item_number, **book))
            elif request.topic:
                for idx, info in self.db.items():
                    if info['topic'] == request.topic:
                        results.append(minibib_pb2.Book(item_number=idx, **info))
        return minibib_pb2.QueryResponse(books=results)

    def Update(self, request, context):
        with self.lock:
            if request.item_number in self.db:
                new_stock = self.db[request.item_number]['stock'] + request.qty
                if new_stock >= 0:
                    self.db[request.item_number]['stock'] = new_stock
                    return minibib_pb2.UpdateResponse(success=True)
        return minibib_pb2.UpdateResponse(success=False)

    def BuyAtomic(self, request, context):
        """
        Atomically checks stock and decrements in a single operation under the lock.

        This prevents the check-then-act race condition that would occur if Buy()
        in pedidos_server.py called Query() and Update() as two separate RPCs:
        two concurrent buyers could both pass the stock check before either
        decremented, resulting in overselling.

        By holding the lock for the entire check-and-decrement, only one buyer
        can proceed at a time for any given item.
        """
        with self.lock:
            book = self.db.get(request.item_number)
            if not book:
                return minibib_pb2.BuyResponse(success=False, message="Item not found")
            if book['stock'] <= 0:
                return minibib_pb2.BuyResponse(success=False, message="Out of stock")
            book['stock'] -= 1
            return minibib_pb2.BuyResponse(success=True, message="Purchase successful")


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    minibib_pb2_grpc.add_CatalogoServicer_to_server(CatalogoService(), server)
    server.add_insecure_port('[::]:50051')
    server.start()
    server.wait_for_termination()


if __name__ == '__main__':
    serve()
