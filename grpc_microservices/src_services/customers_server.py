import grpc
from concurrent import futures
import customers_pb2
import customers_pb2_grpc

# Данные клиентов
customers_db = [
    {"id": 1, "name": "Customer A"},
    {"id": 2, "name": "Customer B"},
    {"id": 3, "name": "Customer C"},
]


class CustomersServiceServicer(customers_pb2_grpc.CustomersServiceServicer):

    def GetCustomers(self, request, context):
        response = customers_pb2.CustomerList()
        for cust in customers_db:
            response.customers.add(id=cust["id"], name=cust["name"])
        return response

    def GetCustomer(self, request, context):
        customer = next((c for c in customers_db if c["id"] == request.customer_id), None)
        if not customer:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details("Customer not found")
            return customers_pb2.CustomerResponse()
        return customers_pb2.CustomerResponse(id=customer["id"], name=customer["name"])


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=5))
    customers_pb2_grpc.add_CustomersServiceServicer_to_server(CustomersServiceServicer(), server)
    server.add_insecure_port('[::]:5003')  # Порт 5003 из 1-й работы
    print(" gRPC Customers Service успешно запущен на порту 5003")
    server.start()
    server.wait_for_termination()


if __name__ == '__main__':
    serve()

