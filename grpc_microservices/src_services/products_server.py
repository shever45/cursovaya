import grpc
from concurrent import futures
import time

# Импортируем сгенерированные gRPC-инструментами классы
import products_pb2
import products_pb2_grpc

# In-memory база данных из первой практической работы
products_db = [
    {"id": 1, "name": "Product A", "price": 10.0},
    {"id": 2, "name": "Product B", "price": 20.0},
    {"id": 3, "name": "Product C", "price": 15.5},
]


# Наследуемся от сгенерированного Servicer-класса
class ProductsServiceServicer(products_pb2_grpc.ProductsServiceServicer):

    def GetProducts(self, request, context):
        """Возвращает список всех товаров"""
        response = products_pb2.ProductList()
        for prod in products_db:
            # Метод add() используется для добавления элементов в repeated-поля
            response.products.add(id=prod["id"], name=prod["name"], price=prod["price"])
        return response

    def GetProduct(self, request, context):
        """Возвращает один товар по ID с обработкой ошибок gRPC"""
        product = next((p for p in products_db if p["id"] == request.product_id), None)

        if not product:
            # Вместо HTTP 404 возвращаем статус-код gRPC NOT_FOUND
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(f"Product with ID {request.product_id} not found")
            return products_pb2.ProductResponse()  # Возвращаем пустую структуру

        return products_pb2.ProductResponse(
            id=product["id"],
            name=product["name"],
            price=product["price"]
        )


def serve():
    # Создаем gRPC сервер с пулом потоков для обработки параллельных запросов
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=5))

    # Регистрируем наш сервис на созданном сервере
    products_pb2_grpc.add_ProductsServiceServicer_to_server(ProductsServiceServicer(), server)

    # Открываем порт для прослушивания (insecure означает отсутствие SSL/TLS шифрования)
    server.add_insecure_port('[::]:5001')
    print(" gRPC Products Service успешно запущен на порту 5001")

    server.start()
    try:
        server.wait_for_termination()  # Удерживаем сервер активным
    except KeyboardInterrupt:
        server.stop(0)


if __name__ == '__main__':
    serve()
