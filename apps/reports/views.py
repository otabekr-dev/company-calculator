from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request

from .serializers import SalesReportSerializer
from .services import sales_report, stock_report

class SalesReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        serializer = SalesReportSerializer(
            data=request.query_params, context={'request':request}
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        report = sales_report(
            user=request.user,
            period=data['period'],
            day=data.get('date'),
            product_ids=data.get('products')
        )

        return Response(report)

class StockReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request:Request) -> Response:
        return Response(stock_report(request.user))