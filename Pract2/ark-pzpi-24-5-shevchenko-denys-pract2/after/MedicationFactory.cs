using System.Collections.Generic;

namespace DoctorGuideApp
{
    public static class MedicationFactory
    {
        private const int MedicationCount = 90;
        private const int InitialQuantity = 10;

        /// <summary>Створює ліки, а потім пов'язує їх із замінниками.</summary>
        public static List<Medication> CreateMedications()
        {
            var medications = new List<Medication>();
            for (int i = 1; i <= MedicationCount; i++)
            {
                medications.Add(new Medication("Ліки " + i, InitialQuantity));
            }
            for (int i = 0; i < MedicationCount; i++)
            {
                medications[i].AddSubstitute(medications[(i + 1) % MedicationCount]);
                medications[i].AddSubstitute(medications[(i + 2) % MedicationCount]);
            }
            return medications;
        }
    }
}
