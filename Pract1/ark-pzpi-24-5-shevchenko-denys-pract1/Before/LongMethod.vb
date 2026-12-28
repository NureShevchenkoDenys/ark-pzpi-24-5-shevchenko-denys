Imports CodingGuidelines.After

Namespace Before

    Public Module LongMethod

        Public Function Process(order As Order) As String
            If order IsNot Nothing Then
                If order.Lines.Count > 0 Then
                    Dim total As Decimal = 0
                    For Each line In order.Lines
                        If line.Quantity > 0 Then
                            total += line.Price * line.Quantity
                        Else
                            Return "Помилка кількості"
                        End If
                    Next
                    If order.Customer.Category = CustomerCategory.Wholesale Then
                        total = total - total * 0.1D
                    ElseIf order.Customer.Category = CustomerCategory.Regular Then
                        If total > 5000 Then
                            total = total - total * 0.05D
                        End If
                    End If
                    If total < 1000 Then
                        total = total + 80
                    End If
                    Return "До сплати: " & total.ToString("0.00")
                Else
                    Return "Порожнє замовлення"
                End If
            Else
                Return "Немає замовлення"
            End If
        End Function

    End Module

End Namespace
