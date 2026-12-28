Imports CodingGuidelines.After
Namespace Before
Public Module BadFormatting
Public Function Total(ByVal lines As List(Of OrderLine)) As Decimal
Dim s As Decimal=0 : For Each l In lines : If l.Quantity>0 Then
s=s+l.Price*l.Quantity
      End If : Next
  Return s
End Function
End Module
End Namespace
