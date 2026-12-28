using System;
using System.Collections.Generic;
using System.Drawing;
using System.Linq;
using System.Windows.Forms;

namespace DoctorGuideApp
{
    public partial class Form1 : Form
    {
        private List<Disease> diseases;
        private MedicationStorage storage;
        private ComboBox diseaseCombo;
        private Button prescribeButton;
        private Button reportButton;
        private RichTextBox infoBox;
        private PictureBox iconBox;
        private List<string> usageLog = new List<string>();

        public Form1()
        {
            this.Text = "Довідник лікаря";
            this.BackColor = Color.FromArgb(30, 60, 180);
            this.Size = new Size(900, 600);

            storage = new MedicationStorage();
            diseases = DiseaseFactory.CreateDiseases(storage);

            diseaseCombo = new ComboBox
            {
                Location = new Point(30, 30),
                Width = 400,
                DropDownStyle = ComboBoxStyle.DropDownList,
                Font = new Font("Segoe UI", 12)
            };
            diseaseCombo.Items.AddRange(diseases.Select(d => d.Name).ToArray());
            diseaseCombo.SelectedIndex = 0;
            this.Controls.Add(diseaseCombo);

            prescribeButton = new Button
            {
                Text = "Сформувати рецепт",
                Location = new Point(450, 25),
                Width = 200,
                Height = 40,
                Font = new Font("Segoe UI", 12, FontStyle.Bold),
                BackColor = Color.FromArgb(0, 120, 215),
                ForeColor = Color.White,
                FlatStyle = FlatStyle.Flat
            };
            prescribeButton.FlatAppearance.BorderSize = 0;
            prescribeButton.MouseEnter += (s, e) => prescribeButton.BackColor = Color.FromArgb(0, 150, 255);
            prescribeButton.MouseLeave += (s, e) => prescribeButton.BackColor = Color.FromArgb(0, 120, 215);
            prescribeButton.Click += PrescribeButton_Click;
            this.Controls.Add(prescribeButton);

            reportButton = new Button
            {
                Text = "Звіт",
                Location = new Point(680, 25),
                Width = 100,
                Height = 40,
                Font = new Font("Segoe UI", 12),
                BackColor = Color.LightBlue,
                FlatStyle = FlatStyle.Flat
            };
            reportButton.Click += ReportButton_Click;
            this.Controls.Add(reportButton);

            infoBox = new RichTextBox
            {
                Location = new Point(30, 90),
                Size = new Size(820, 450),
                Font = new Font("Segoe UI", 12),
                ReadOnly = true,
                BackColor = Color.FromArgb(230, 240, 255),
                ForeColor = Color.Black
            };
            this.Controls.Add(infoBox);

            iconBox = new PictureBox
            {
                Location = new Point(800, 20),
                Size = new Size(48, 48),
                Image = SystemIcons.Information.ToBitmap(),
                SizeMode = PictureBoxSizeMode.StretchImage
            };
            this.Controls.Add(iconBox);
        }

        private void PrescribeButton_Click(object sender, EventArgs e)
        {
            var disease = diseases[diseaseCombo.SelectedIndex];
            string info = $"🔹 Назва: {disease.Name}\r\n";
            info += $"🔸 Симптоми: {string.Join(", ", disease.Symptoms)}\r\n";
            info += $"🔸 Процедури: {string.Join(", ", disease.Procedures)}\r\n";
            info += $"💊 Ліки:\r\n";

            foreach (var (medication, quantity) in disease.RecommendedMedications)
            {
                string status = "✅";
                string usedName = medication.Name;

                if (!storage.HasEnough(medication, quantity))
                {
                    Medication substitute = storage.FindSubstitute(medication);
                    if (substitute != null)
                    {
                        status = "🔄 (замінено на " + substitute.Name + ")";
                        usedName = substitute.Name;
                    }
                    else
                        status = "❌";
                }

                info += $"   - {medication.Name}: {quantity} шт. {status}\r\n";
                usageLog.Add($"{DateTime.Now}: {usedName} - {quantity} шт. ({status})");
            }

            infoBox.Text = info;
            MessageBox.Show("✅ Рецепт сформовано успішно!", "Результат", MessageBoxButtons.OK, MessageBoxIcon.Information);

            foreach (var (medication, quantity) in disease.RecommendedMedications)
            {
                if (storage.HasEnough(medication, quantity))
                    storage.Take(medication, quantity);
                else
                {
                    Medication substitute = storage.FindSubstitute(medication);
                    if (substitute != null && storage.HasEnough(substitute, quantity))
                        storage.Take(substitute, quantity);
                }
            }
        }

        private void ReportButton_Click(object sender, EventArgs e)
        {
            string logText = string.Join("\r\n", usageLog);
            MessageBox.Show(logText == "" ? "Жодного медикаменту ще не використано." : logText,
                "📋 Звіт про використані ліки", MessageBoxButtons.OK, MessageBoxIcon.Information);
        }
    }
}
