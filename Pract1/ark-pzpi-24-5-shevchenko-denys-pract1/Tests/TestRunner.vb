Namespace Tests

    ''' <summary>Мінімальний засіб запуску тестів без зовнішніх бібліотек.</summary>
    Public Module TestRunner

        Private failureCount As Integer

        Public Function RunAll() As Integer
            Dim tests = GetType(PriceCalculatorTests).GetMethods().
                Where(Function(method) method.IsStatic AndAlso method.ReturnType Is GetType(Void)).
                ToList()
            For Each test In tests
                Dim failuresBefore = failureCount
                test.Invoke(Nothing, Nothing)
                Console.WriteLine($"[{If(failureCount = failuresBefore, " OK ", "FAIL")}] {test.Name}")
            Next
            Console.WriteLine($"Тестів: {tests.Count}, помилок: {failureCount}")
            Return If(failureCount = 0, 0, 1)
        End Function

        Public Sub AssertEqual(Of T)(expected As T, actual As T)
            If Not EqualityComparer(Of T).Default.Equals(expected, actual) Then
                failureCount += 1
                Console.WriteLine($"  Очікувалося {expected}, отримано {actual}")
            End If
        End Sub

        Public Sub AssertThrows(Of TException As Exception)(action As Action)
            Try
                action()
            Catch exception As TException
                Return
            End Try
            failureCount += 1
            Console.WriteLine($"  Очікувався виняток {GetType(TException).Name}")
        End Sub

    End Module

End Namespace
