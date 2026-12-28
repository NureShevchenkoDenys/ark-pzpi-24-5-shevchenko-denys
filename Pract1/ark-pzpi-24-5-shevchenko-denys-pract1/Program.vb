Imports System.Text
Imports CodingGuidelines.Tests

''' <summary>Точка входу: демонстрація прикладів або запуск тестів.</summary>
Module Program

    Function Main(arguments As String()) As Integer
        Console.OutputEncoding = Encoding.UTF8
        If arguments.Contains("test") Then
            Return TestRunner.RunAll()
        End If
        Demonstration.Show()
        Return 0
    End Function

End Module
