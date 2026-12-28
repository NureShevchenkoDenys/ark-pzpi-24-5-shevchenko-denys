Namespace After

    ''' <summary>Обчислює вартість замовлення з урахуванням знижки та доставки.</summary>
    Public Module PriceCalculator

        Private Const RegularDiscountRate As Decimal = 0.05D
        Private Const WholesaleDiscountRate As Decimal = 0.1D
        Private Const RegularDiscountThreshold As Decimal = 5000D
        Private Const FreeDeliveryThreshold As Decimal = 1000D
        Private Const DeliveryPrice As Decimal = 80D

        ''' <summary>Обчислює остаточну суму до сплати.</summary>
        ''' <param name="order">Замовлення, перевірене під час створення.</param>
        ''' <returns>Сума у гривнях разом із доставкою.</returns>
        ''' <exception cref="ArgumentNullException">Замовлення не задано.</exception>
        Public Function CalculatePayment(order As Order) As Decimal
            ArgumentNullException.ThrowIfNull(order)
            Dim linesTotal = CalculateLinesTotal(order.Lines)
            Dim discounted = linesTotal - CalculateDiscount(order.Customer.Category, linesTotal)
            Return discounted + CalculateDelivery(discounted)
        End Function

        Public Function CalculateLinesTotal(lines As IEnumerable(Of OrderLine)) As Decimal
            Return lines.Sum(Function(line) line.Amount)
        End Function

        Public Function CalculateDiscount(category As CustomerCategory, amount As Decimal) As Decimal
            Select Case category
                Case CustomerCategory.Wholesale
                    Return amount * WholesaleDiscountRate
                Case CustomerCategory.Regular
                    Return If(amount > RegularDiscountThreshold, amount * RegularDiscountRate, 0D)
                Case Else
                    Return 0D
            End Select
        End Function

        Private Function CalculateDelivery(amount As Decimal) As Decimal
            Return If(amount < FreeDeliveryThreshold, DeliveryPrice, 0D)
        End Function

    End Module

End Namespace
