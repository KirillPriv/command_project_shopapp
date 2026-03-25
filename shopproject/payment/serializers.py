from rest_framework import serializers


class PaymentSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    card_number = serializers.CharField(max_length=8)
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
