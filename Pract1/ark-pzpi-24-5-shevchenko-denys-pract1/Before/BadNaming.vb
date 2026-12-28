Imports CodingGuidelines.After

Namespace Before

    Public Module m1

        Public Function calc(l As List(Of OrderLine), f As Boolean) As Decimal
            Dim x As Decimal = 0
            For Each i In l
                x += i.Price * i.Quantity
            Next
            If f Then x = x * 0.9D
            Return x
        End Function

    End Module

End Namespace
