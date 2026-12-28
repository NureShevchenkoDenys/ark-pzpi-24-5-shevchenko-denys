using System;
using System.Collections.Generic;
using System.Linq;

namespace DoctorGuideApp
{
    public class Disease
    {
        public string Name { get; set; }
        public List<string> Symptoms { get; set; }
        public List<string> Procedures { get; set; }
        public Dictionary<string, int> RecommendedMedications { get; set; }
    }

    public class Medication
    {
        public string Name { get; set; }
        public int Quantity { get; set; }
        public List<string> Substitutes { get; set; }
    }

    public class MedicationStorage
    {
        public List<Medication> Medications { get; set; }

        public MedicationStorage()
        {
            Medications = MedicationFactory.CreateMedications();
        }

        public string FindSubstitute(string medName)
        {
            var med = Medications.FirstOrDefault(m => m.Name == medName);
            if (med == null) return null;
            foreach (var sub in med.Substitutes)
            {
                var subObj = Medications.FirstOrDefault(m => m.Name == sub && m.Quantity > 0);
                if (subObj != null) return sub;
            }
            return null;
        }
    }

    public static class DiseaseFactory
    {
        public static List<Disease> CreateDiseases()
        {
            var diseases = new List<Disease>();
            for (int i = 0; i < 30; i++)
            {
                diseases.Add(new Disease
                {
                    Name = "Хвороба " + (i + 1),
                    Symptoms = new List<string> { "Симптом A" + i, "Симптом B" + i, "Симптом C" + i },
                    Procedures = new List<string> { "Процедура A" + i, "Процедура B" + i, "Процедура C" + i },
                    RecommendedMedications = new Dictionary<string, int>
                    {
                        { "Ліки " + ((i * 3) % 90 + 1), 2 },
                        { "Ліки " + ((i * 3 + 1) % 90 + 1), 1 },
                        { "Ліки " + ((i * 3 + 2) % 90 + 1), 3 }
                    }
                });
            }
            return diseases;
        }
    }

    public static class MedicationFactory
    {
        public static List<Medication> CreateMedications()
        {
            var meds = new List<Medication>();
            for (int i = 1; i <= 90; i++)
            {
                meds.Add(new Medication
                {
                    Name = "Ліки " + i,
                    Quantity = 10,
                    Substitutes = new List<string>
                    {
                        "Ліки " + ((i % 90) + 1),
                        "Ліки " + (((i + 1) % 90) + 1)
                    }
                });
            }
            return meds;
        }
    }
}
