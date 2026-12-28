Imports System.IO
Imports CodingGuidelines.After
Imports CodingGuidelines.Before

''' <summary>Показує, чим поведінка невдалих прикладів відрізняється від поведінки вдалих.</summary>
Module Demonstration

    Sub Show()
        ShowTyping()
        ShowShortCircuit()
        ShowErrorHandling()
    End Sub

    Private Sub ShowTyping()
        Console.WriteLine("Неявне перетворення типів")
        Console.WriteLine($"  до:    {ImplicitTyping.AddDelivery("100", 50)}, " &
                          $"{ImplicitTyping.DescribeDelivery("100", "50")}")
        Console.WriteLine($"  після: {DeliveryCost.Add("100", 50D)}")
    End Sub

    Private Sub ShowShortCircuit()
        Console.WriteLine("Перевірка відсутнього покупця")
        Try
            Console.WriteLine($"  до:    {EagerConditions.IsWholesale(Nothing)}")
        Catch exception As NullReferenceException
            Console.WriteLine($"  до:    {exception.GetType().Name}")
        End Try
        Console.WriteLine($"  після: {CustomerRules.IsWholesale(Nothing)}")
    End Sub

    Private Sub ShowErrorHandling()
        Dim lines = {"100", "помилка", "50"}
        Dim path = IO.Path.GetTempFileName()
        Try
            File.WriteAllLines(path, lines)
            Console.WriteLine("Читання пошкодженого файлу")
            Console.WriteLine($"  до:    сума {IgnoredErrors.ReadTotal(path)}")
            Console.WriteLine($"  після: сума {PriceListReader.ReadTotal(path)}")
        Catch exception As PriceListException
            Console.WriteLine($"  після: {exception.InnerException.GetType().Name}")
        Finally
            File.Delete(path)
        End Try
    End Sub

End Module
