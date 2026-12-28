using System.Collections.Generic;

namespace DoctorGuideApp
{
    public static class DiseaseFactory
    {
        private const int DiseaseCount = 30;

        /// <summary>Створює довідник хвороб із посиланнями на ліки складу.</summary>
        public static List<Disease> CreateDiseases(MedicationStorage storage)
        {
            var diseases = new List<Disease>();
            for (int i = 0; i < DiseaseCount; i++)
            {
                diseases.Add(new Disease
                {
                    Name = "Хвороба " + (i + 1),
                    Symptoms = new List<string> { "Симптом A" + i, "Симптом B" + i, "Симптом C" + i },
                    Procedures = new List<string> { "Процедура A" + i, "Процедура B" + i, "Процедура C" + i },
                    RecommendedMedications = new Dictionary<Medication, int>
                    {
                        { storage.GetMedication("Ліки " + (i * 3 + 1)), 2 },
                        { storage.GetMedication("Ліки " + (i * 3 + 2)), 1 },
                        { storage.GetMedication("Ліки " + (i * 3 + 3)), 3 }
                    }
                });
            }
            return diseases;
        }
    }
}
