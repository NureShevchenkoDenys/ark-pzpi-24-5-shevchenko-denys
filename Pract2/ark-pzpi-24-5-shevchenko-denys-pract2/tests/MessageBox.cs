using System.Windows.Forms;

namespace DoctorGuideApp
{
    /// <summary>
    /// Замінює вікно повідомлення під час тестування. Тип із простору імен
    /// застосунку має перевагу над типом із System.Windows.Forms, тому код
    /// форми залишається незмінним.
    /// </summary>
    internal static class MessageBox
    {
        public static string LastText { get; private set; }

        public static DialogResult Show(
            string text, string caption, MessageBoxButtons buttons, MessageBoxIcon icon)
        {
            LastText = text;
            return DialogResult.OK;
        }
    }
}
