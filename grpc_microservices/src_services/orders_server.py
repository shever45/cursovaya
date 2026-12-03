import grpc
from concurrent import futures
#import orders_db_mock  # Для разделения, или храним прямо тут:
import orders_pb2
import orders_pb2_grpc

# In-memory хранилище заказов
orders_db = []


class OrdersServiceServicer(orders_pb2_grpc.OrdersServiceServicer):

    def GetOrders(self, request, context):
        response = orders_pb2.OrderList()
        for order in orders_db:
            response.orders.add(
                id=order["id"],
                product_id=order["product_id"],
                customer_id=order["customer_id"],
                quantity=order["quantity"]
            )
        return response

    def CreateOrder(self, request, context):
        """Создание нового заказа. Демонстрирует работу с POST-аналогом"""
        # Генерируем новый ID заказа
        new_id = len(orders_db) + 1

        # Сохраняем в нашу "базу данных" данные, пришедшие из gRPC-запроса
        new_order = {
            "id": new_id,
            "product_id": request.product_id,
            "customer_id": request.customer_id,
            "quantity": request.quantity
        }
        orders_db.append(new_order)
        print(f"Создан новый заказ во внутренней БД: {new_order}")

        # Возвращаем созданный объект обратно в шлюз
        return orders_pb2.OrderResponse(
            id=new_order["id"],
            product_id=new_order["product_id"],
            customer_id=new_order["customer_id"],
            quantity=new_order["quantity"]
        )


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=5))
    orders_pb2_grpc.add_OrdersServiceServicer_to_server(OrdersServiceServicer(), server)
    server.add_insecure_port('[::]:5002')  # Порт 5002 из 1-й работы
    print(" gRPC Orders Service успешно запущен на порту 5002")
    server.start()
    server.wait_for_termination()


if __name__ == '__main__':
    serve()
