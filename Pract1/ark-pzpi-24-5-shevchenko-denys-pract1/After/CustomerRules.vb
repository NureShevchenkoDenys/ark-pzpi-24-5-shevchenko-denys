Namespace After

    Public Module CustomerRules

        Public Function IsWholesale(customer As Customer) As Boolean
            Return customer IsNot Nothing AndAlso
                customer.Category = CustomerCategory.Wholesale
        End Function

    End Module

End Namespace
