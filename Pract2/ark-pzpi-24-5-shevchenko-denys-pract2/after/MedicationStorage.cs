using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;

namespace DoctorGuideApp
{
    /// <summary>Склад: єдина точка доступу до ліків та їх залишків.</summary>
    public class MedicationStorage
    {
        private readonly Dictionary<string, Medication> medications;

        public MedicationStorage()
        {
            medications = MedicationFactory.CreateMedications().ToDictionary(m => m.Name);
        }

        /// <summary>Повертає спільний екземпляр ліків за назвою.</summary>
        public Medication GetMedication(string name)
        {
            bool isKnown = medications.TryGetValue(name, out Medication medication);
            Debug.Assert(isKnown, $"Ліки «{name}» відсутні в довіднику");
            return medication;
        }

        public bool HasEnough(Medication medication, int quantity)
        {
            Debug.Assert(quantity > 0, "Потрібна кількість має бути додатною");
            return medication.Quantity >= quantity;
        }

        public void Take(Medication medication, int quantity)
        {
            medication.Take(quantity);
        }

        /// <summary>Шукає перший замінник, який є на складі.</summary>
        public Medication FindSubstitute(Medication medication)
        {
            return medication.Substitutes.FirstOrDefault(m => m.Quantity > 0);
        }
    }
}
