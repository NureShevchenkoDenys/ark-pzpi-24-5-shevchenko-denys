Imports System.IO

Namespace Before

    Public Module IgnoredErrors

        Public Function ReadTotal(path As String) As Decimal
            On Error Resume Next
            Dim total As Decimal = 0
            Dim reader As New StreamReader(path)
            Do Until reader.EndOfStream
                total += CDec(reader.ReadLine())
            Loop
            reader.Close()
            Return total
        End Function

    End Module

End Namespace
