Namespace Before

    Public Module NoisyComments

        ' Функція
        Public Function Vat(price As Decimal) As Decimal
            ' оголошуємо змінну
            Dim r As Decimal
            ' множимо ціну на 0.07
            r = price * 0.2D
            ' r = price * 0.18D
            ' повертаємо r
            Return r
        End Function

    End Module

End Namespace
