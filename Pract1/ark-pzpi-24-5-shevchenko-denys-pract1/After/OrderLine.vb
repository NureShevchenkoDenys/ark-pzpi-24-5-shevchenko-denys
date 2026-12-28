Namespace After

    ''' <summary>Рядок замовлення з ціною та кількістю товару.</summary>
    Public Class OrderLine

        Public Sub New(price As Decimal, quantity As Integer)
            ArgumentOutOfRangeException.ThrowIfNegative(price)
            ArgumentOutOfRangeException.ThrowIfNegativeOrZero(quantity)
            Me.Price = price
            Me.Quantity = quantity
        End Sub

        Public ReadOnly Property Price As Decimal

        Public ReadOnly Property Quantity As Integer

        Public ReadOnly Property Amount As Decimal
            Get
                Return Price * Quantity
            End Get
        End Property

    End Class

End Namespace
