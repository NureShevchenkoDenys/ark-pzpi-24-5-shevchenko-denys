using System.Collections.Generic;

namespace DoctorGuideApp
{
    public class Disease
    {
        public string Name { get; set; }
        public List<string> Symptoms { get; set; }
        public List<string> Procedures { get; set; }

        /// <summary>Призначені ліки та їх кількість у штуках.</summary>
        public Dictionary<Medication, int> RecommendedMedications { get; set; }
    }
}
