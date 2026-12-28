Namespace After

    ''' <summary>Замовлення покупця, що містить щонайменше один рядок.</summary>
    Public Class Order

        Public Sub New(customer As Customer, lines As IEnumerable(Of OrderLine))
            ArgumentNullException.ThrowIfNull(customer)
            ArgumentNullException.ThrowIfNull(lines)
            Me.Customer = customer
            Me.Lines = lines.ToList()
            If Me.Lines.Count = 0 Then
                Throw New ArgumentException("Замовлення не містить товарів.", NameOf(lines))
            End If
        End Sub

        Public ReadOnly Property Customer As Customer

        Public ReadOnly Property Lines As IReadOnlyList(Of OrderLine)

    End Class

End Namespace
