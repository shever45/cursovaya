import string

from fastapi import FastAPI, HTTPException
import grpc

# Импортируем сгенерированные файлы контрактов (зависят от компиляции proto)
import products_pb2
import products_pb2_grpc
import customers_pb2
import customers_pb2_grpc
import orders_pb2
import orders_pb2_grpc

app = FastAPI(title="API Gateway (REST to gRPC Proxy)", version="2.0.0")

# Адреса наших gRPC-сервисов
PRODUCTS_GRPC_TARGET = "localhost:5001"
ORDERS_GRPC_TARGET = "localhost:5002"
CUSTOMERS_GRPC_TARGET = "localhost:5003"


# Функция-помощник для обработки ошибок gRPC сетевого уровня и бизнес-логики
def handle_grpc_error(e: grpc.RpcError, service_name: string):
    code = e.code()
    # Если микросервис выключен/упал
    if code == grpc.StatusCode.UNAVAILABLE:
        raise HTTPException(status_code=503, detail=f"gRPC {service_name} Service is unavailable")
    # Если объект не найден
    elif code == grpc.StatusCode.NOT_FOUND:
        raise HTTPException(status_code=404, detail=e.details())
    # Общая непредвиденная ошибка
    raise HTTPException(status_code=500, detail=f"Internal gRPC error: {e.details()}")


# === РАБОТА С ТОВАРАМИ ===

@app.get("/products")
async def get_products():
    """Принимает REST GET-запрос, вызывает gRPC процедуру, отдает JSON"""
    try:
        # Открываем небезопасный канал (insecure_channel) к gRPC серверу товаров
        with grpc.insecure_channel(PRODUCTS_GRPC_TARGET) as channel:
            # Создаем клиентскую "заглушку" (Stub)
            stub = products_pb2_grpc.ProductsServiceStub(channel)
            # Вызываем удаленную процедуру, передавая пустое сообщение (Empty)
            grpc_response = stub.GetProducts(products_pb2.Empty())

            # Маппим бинарный Protobuf-ответ обратно в нативный Python-список словарей.
            # FastAPI автоматически сериализует этот список в JSON-текст для фронтенда.
            return [{"id": p.id, "name": p.name, "price": p.price} for p in grpc_response.products]
    except grpc.RpcError as e:
        handle_grpc_error(e, "Products")


@app.get("/products/{product_id}")
async def get_product(product_id: int):
    try:
        with grpc.insecure_channel(PRODUCTS_GRPC_TARGET) as channel:
            stub = products_pb2_grpc.ProductsServiceStub(channel)
            # Передаем типизированный запрос с product_id
            grpc_response = stub.GetProduct(products_pb2.ProductRequest(product_id=product_id))
            return {"id": grpc_response.id, "name": grpc_response.name, "price": grpc_response.price}
    except grpc.RpcError as e:
        handle_grpc_error(e, "Products")


# === РАБОТА С ЗАКАЗАМИ ===

@app.get("/orders")
async def get_orders():
    try:
        with grpc.insecure_channel(ORDERS_GRPC_TARGET) as channel:
            stub = orders_pb2_grpc.OrdersServiceStub(channel)
            grpc_response = stub.GetOrders(orders_pb2.Empty())
            return [
                {
                    "id": o.id,
                    "product_id": o.product_id,
                    "customer_id": o.customer_id,
                    "quantity": o.quantity
                }
                for o in grpc_response.orders
            ]
    except grpc.RpcError as e:
        handle_grpc_error(e, "Orders")


@app.post("/orders")
async def create_order(order: dict):
    """Принимает JSON из тела запроса, конвертирует в Protobuf, отправляет в gRPC"""
    try:
        with grpc.insecure_channel(ORDERS_GRPC_TARGET) as channel:
            stub = orders_pb2_grpc.OrdersServiceStub(channel)

            # Извлекаем JSON-поля, пришедшие от Flask-приложения, и упаковываем их в gRPC структуру
            grpc_request = orders_pb2.CreateOrderRequest(
                product_id=int(order["product_id"]),
                customer_id=int(order["customer_id"]),
                quantity=int(order["quantity"])
            )

            # Отправляем на gRPC-сервер заказов
            grpc_response = stub.CreateOrder(grpc_request)

            return {
                "id": grpc_response.id,
                "product_id": grpc_response.product_id,
                "customer_id": grpc_response.customer_id,
                "quantity": grpc_response.quantity
            }
    except (grpc.RpcError, KeyError, ValueError) as e:
        if isinstance(e, grpc.RpcError):
            handle_grpc_error(e, "Orders")
        raise HTTPException(status_code=400, detail=f"Bad request dataset: {str(e)}")


# === РАБОТА С КЛИЕНТАМИ ===

@app.get("/customers")
async def get_customers():
    try:
        with grpc.insecure_channel(CUSTOMERS_GRPC_TARGET) as channel:
            stub = customers_pb2_grpc.CustomersServiceStub(channel)
            grpc_response = stub.GetCustomers(customers_pb2.Empty())
            return [{"id": c.id, "name": c.name} for c in grpc_response.customers]
    except grpc.RpcError as e:
        handle_grpc_error(e, "Customers")


@app.get("/customers/{customer_id}")
async def get_customer(customer_id: int):
    try:
        with grpc.insecure_channel(CUSTOMERS_GRPC_TARGET) as channel:
            stub = customers_pb2_grpc.CustomersServiceStub(channel)
            grpc_response = stub.GetCustomer(customers_pb2.CustomerRequest(customer_id=customer_id))
            return {"id": grpc_response.id, "name": grpc_response.name}
    except grpc.RpcError as e:
        handle_grpc_error(e, "Customers")
