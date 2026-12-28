Namespace Before

    Public Module MagicNumbers

        Public Function Discount(category As Integer, amount As Decimal) As Decimal
            If category = 2 And amount > 5000 Then
                Return amount * 0.05D
            ElseIf category = 3 Then
                Return amount * 0.1D
            End If
            Return 0
        End Function

    End Module

End Namespace
