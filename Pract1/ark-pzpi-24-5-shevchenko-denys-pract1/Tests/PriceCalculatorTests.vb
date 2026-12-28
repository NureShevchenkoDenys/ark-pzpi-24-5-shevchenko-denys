Imports System.IO
Imports CodingGuidelines.After

Namespace Tests

    ''' <summary>Тести, що описують правила розрахунку вартості замовлення.</summary>
    Public Module PriceCalculatorTests

        Public Sub SmallRetailOrderIncludesDelivery()
            Dim order = CreateOrder(CustomerCategory.Retail, price:=300D, quantity:=2)
            AssertEqual(680D, PriceCalculator.CalculatePayment(order))
        End Sub

        Public Sub WholesaleOrderGetsTenPercentDiscount()
            Dim order = CreateOrder(CustomerCategory.Wholesale, price:=1000D, quantity:=2)
            AssertEqual(1800D, PriceCalculator.CalculatePayment(order))
        End Sub

        Public Sub RegularDiscountStartsAboveThreshold()
            AssertEqual(0D, PriceCalculator.CalculateDiscount(CustomerCategory.Regular, 5000D))
            AssertEqual(300D, PriceCalculator.CalculateDiscount(CustomerCategory.Regular, 6000D))
        End Sub

        Public Sub InvalidDataIsRejected()
            AssertThrows(Of ArgumentOutOfRangeException)(Function() New OrderLine(10D, 0))
            AssertThrows(Of ArgumentException)(
                Function() New Order(New Customer("Тест", CustomerCategory.Retail), Array.Empty(Of OrderLine)()))
            AssertThrows(Of FormatException)(Sub() DeliveryCost.Add("сто", 50D))
        End Sub

        Public Sub MissingCustomerIsNotWholesale()
            AssertEqual(False, CustomerRules.IsWholesale(Nothing))
        End Sub

        Public Sub PriceListIsSummedOrRejected()
            Dim validLines = {"10.50", "20"}
            Dim invalidLines = {"10", "помилка"}
            Dim path = IO.Path.GetTempFileName()
            Try
                File.WriteAllLines(path, validLines)
                AssertEqual(30.5D, PriceListReader.ReadTotal(path))
                File.WriteAllLines(path, invalidLines)
                AssertThrows(Of PriceListException)(Sub() PriceListReader.ReadTotal(path))
            Finally
                File.Delete(path)
            End Try
        End Sub

        Private Function CreateOrder(
            category As CustomerCategory, price As Decimal, quantity As Integer) As Order
            Return New Order(New Customer("Тест", category), {New OrderLine(price, quantity)})
        End Function

    End Module

End Namespace
