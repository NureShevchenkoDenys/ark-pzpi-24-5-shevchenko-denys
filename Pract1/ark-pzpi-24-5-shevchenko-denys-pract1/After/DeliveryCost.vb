Imports System.Globalization

Namespace After

    Public Module DeliveryCost

        ''' <summary>Додає вартість доставки до ціни, введеної користувачем.</summary>
        ''' <exception cref="FormatException">Текст не є числом.</exception>
        Public Function Add(priceText As String, delivery As Decimal) As Decimal
            Dim price = Decimal.Parse(priceText, CultureInfo.InvariantCulture)
            Return price + delivery
        End Function

    End Module

End Namespace
