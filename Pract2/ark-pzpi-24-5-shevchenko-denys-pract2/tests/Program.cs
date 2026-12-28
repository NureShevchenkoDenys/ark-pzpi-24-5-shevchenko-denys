using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows.Forms;

namespace DoctorGuideApp
{
    /// <summary>
    /// Характеризаційний тест: записує видиму поведінку форми у протокол.
    /// Протоколи версій до та після рефакторингу мають збігатися.
    /// </summary>
    internal static class Program
    {
        private const int PrescriptionCount = 2000;
        private const int RandomSeed = 2026;
        private const BindingFlags Private = BindingFlags.Instance | BindingFlags.NonPublic;

        [STAThread]
        private static void Main(string[] arguments)
        {
            var protocol = new StringBuilder();
            using (var form = new Form1())
            {
                RecordPrescriptions(form, protocol);
            }
            File.WriteAllText(arguments[0], protocol.ToString());
        }

        private static void RecordPrescriptions(Form1 form, StringBuilder protocol)
        {
            var random = new Random(RandomSeed);
            var combo = Read<ComboBox>(form, "diseaseCombo");
            for (int i = 0; i < PrescriptionCount; i++)
            {
                // Половина рецептів припадає на перші хвороби, щоб вичерпати їх ліки.
                int limit = i % 2 == 0 ? 3 : combo.Items.Count;
                combo.SelectedIndex = random.Next(limit);
                Invoke(form, "PrescribeButton_Click");
                protocol.AppendLine(Read<RichTextBox>(form, "infoBox").Text);
                protocol.AppendLine(string.Join(" ", ReadStock(form)));
            }
            Invoke(form, "ReportButton_Click");
            // Дата й час у журналі різні для кожного запуску.
            protocol.AppendLine(Regex.Replace(MessageBox.LastText, @"(?m)^.*?: ", ""));
        }

        private static IEnumerable<int> ReadStock(Form1 form)
        {
            object storage = Read<object>(form, "storage");
            object items = storage.GetType().GetFields(Private).Single().GetValue(storage);
            var medications = items is IDictionary dictionary ? dictionary.Values : (IEnumerable)items;
            return medications.Cast<Medication>().Select(m => m.Quantity);
        }

        private static T Read<T>(Form1 form, string field)
        {
            return (T)typeof(Form1).GetField(field, Private).GetValue(form);
        }

        private static void Invoke(Form1 form, string method)
        {
            typeof(Form1).GetMethod(method, Private).Invoke(form, new object[] { form, EventArgs.Empty });
        }
    }
}
