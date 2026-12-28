Namespace After

    ''' <summary>Категорія покупця, від якої залежить знижка.</summary>
    Public Enum CustomerCategory
        Retail
        Regular
        Wholesale
    End Enum

    Public Class Customer

        Public Sub New(name As String, category As CustomerCategory)
            Me.Name = name
            Me.Category = category
        End Sub

        Public ReadOnly Property Name As String

        Public ReadOnly Property Category As CustomerCategory

    End Class

End Namespace
