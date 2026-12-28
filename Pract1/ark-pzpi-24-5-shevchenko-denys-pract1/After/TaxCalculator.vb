Namespace After

    Public Module TaxCalculator

        ' Основна ставка ПДВ за пунктом 193.1 Податкового кодексу України.
        Private Const VatRate As Decimal = 0.2D

        Public Function CalculateVat(price As Decimal) As Decimal
            Return price * VatRate
        End Function

    End Module

End Namespace
