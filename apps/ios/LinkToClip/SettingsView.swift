import SwiftUI

struct SettingsView: View {
    @Binding var apiBase: String
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    TextField("https://api.example.com", text: $apiBase)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                        .keyboardType(.URL)
                        .environment(\.layoutDirection, .leftToRight)
                        .multilineTextAlignment(.leading)
                } header: {
                    Text("عنوان الخادم")
                } footer: {
                    Text("نفس الخادم اللي بيشغّل الموقع. لو مش عارفه اسأل اللي نشر التطبيق، أو استخدم نسخة المتصفح من غير إعدادات.")
                }

                Section {
                    Button("استعادة العنوان الافتراضي") {
                        apiBase = AppConfig.defaultAPIBase
                    }
                }

                Section("عن التطبيق") {
                    LabeledContent("الإصدار", value: AppConfig.appVersion)
                    Link("المستودع على GitHub", destination: AppConfig.repository)
                    Text("النسخة دي واجهة SwiftUI حقيقية لنفس خدمة LinkToClip. يمكن كمان تثبيت الموقع كتطبيق من Safari ← إضافة إلى الشاشة الرئيسية، من غير أي إعداد.")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                }
            }
            .navigationTitle("الإعدادات")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("تم") { dismiss() }
                }
            }
        }
    }
}
