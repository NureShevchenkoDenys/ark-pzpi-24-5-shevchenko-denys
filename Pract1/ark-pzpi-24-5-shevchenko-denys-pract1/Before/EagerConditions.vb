Imports CodingGuidelines.After

Namespace Before

    Public Module EagerConditions

        Public Function IsWholesale(customer As Customer) As Boolean
            Return customer IsNot Nothing And customer.Category = CustomerCategory.Wholesale
        End Function

    End Module

End Namespace
