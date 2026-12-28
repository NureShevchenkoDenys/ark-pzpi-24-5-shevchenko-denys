using System.Collections.Generic;
using System.Diagnostics;

namespace DoctorGuideApp
{
    /// <summary>Лікарський засіб, єдиний екземпляр якого належить складу.</summary>
    public class Medication
    {
        private readonly List<Medication> substitutes = new List<Medication>();

        public Medication(string name, int quantity)
        {
            Debug.Assert(!string.IsNullOrWhiteSpace(name), "Назва ліків не може бути порожньою");
            Debug.Assert(quantity >= 0, "Залишок ліків не може бути від'ємним");
            Name = name;
            Quantity = quantity;
        }

        public string Name { get; }

        public int Quantity { get; private set; }

        public IReadOnlyList<Medication> Substitutes => substitutes;

        public void AddSubstitute(Medication substitute)
        {
            Debug.Assert(substitute != null, "Замінник має існувати на складі");
            Debug.Assert(substitute != this, "Ліки не можуть замінювати самі себе");
            substitutes.Add(substitute);
        }

        /// <summary>Зменшує залишок; достатню кількість перевіряє викликач.</summary>
        public void Take(int quantity)
        {
            Debug.Assert(quantity > 0, "Кількість для видачі має бути додатною");
            Debug.Assert(quantity <= Quantity, "Не можна видати більше, ніж є на складі");
            Quantity -= quantity;
        }
    }
}
