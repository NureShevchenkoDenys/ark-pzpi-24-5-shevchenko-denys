Imports System.Globalization
Imports System.IO

Namespace After

    ''' <summary>Помилка читання прайс-листа, зрозуміла користувачеві.</summary>
    Public Class PriceListException
        Inherits Exception

        Public Sub New(message As String, innerException As Exception)
            MyBase.New(message, innerException)
        End Sub

    End Class

    Public Module PriceListReader

        ''' <summary>Обчислює суму цін із файлу, де кожен рядок містить одне число.</summary>
        ''' <exception cref="PriceListException">Файл недоступний або пошкоджений.</exception>
        Public Function ReadTotal(path As String) As Decimal
            Try
                Dim total = 0D
                Using reader As New StreamReader(path)
                    Do Until reader.EndOfStream
                        total += Decimal.Parse(reader.ReadLine(), CultureInfo.InvariantCulture)
                    Loop
                End Using
                Return total
            Catch exception As IOException
                Throw New PriceListException($"Не вдалося прочитати файл «{path}».", exception)
            Catch exception As FormatException
                Throw New PriceListException($"Файл «{path}» містить не числове значення.", exception)
            End Try
        End Function

    End Module

End Namespace
