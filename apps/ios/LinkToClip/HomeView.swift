import SwiftUI

struct HomeView: View {
    @AppStorage("apiBase") private var apiBase = AppConfig.defaultAPIBase
    @State private var link = ""
    @State private var analysis: Analysis?
    @State private var isLoading = false
    @State private var error: String?
    @State private var showSettings = false
    @State private var showResult = false

    private let platforms = ["YouTube", "SoundCloud", "Facebook", "Instagram", "TikTok", "X"]

    private var client: APIClient {
        APIClient(base: URL(string: apiBase) ?? URL(string: AppConfig.defaultAPIBase)!)
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    header
                    inputCard
                    if let error {
                        Label(error, systemImage: "exclamationmark.triangle.fill")
                            .font(.footnote)
                            .foregroundStyle(Theme.danger)
                            .padding(.horizontal, 4)
                    }
                    notice
                }
                .padding(.horizontal, 18)
                .padding(.top, 10)
                .padding(.bottom, 30)
            }
            .background(Theme.page.ignoresSafeArea())
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button {
                        showSettings = true
                    } label: {
                        Image(systemName: "gearshape")
                    }
                    .accessibilityLabel("الإعدادات")
                }
            }
            .sheet(isPresented: $showSettings) {
                SettingsView(apiBase: $apiBase)
            }
            .navigationDestination(isPresented: $showResult) {
                if let analysis {
                    MediaView(analysis: analysis, client: client)
                }
            }
        }
    }

    private var header: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(spacing: 12) {
                ZStack {
                    RoundedRectangle(cornerRadius: 14, style: .continuous)
                        .fill(LinearGradient(colors: [Theme.brand, Theme.brandDeep],
                                             startPoint: .topLeading,
                                             endPoint: .bottomTrailing))
                    Image(systemName: "link")
                        .font(.title3.weight(.bold))
                        .foregroundStyle(.white)
                }
                .frame(width: 46, height: 46)

                VStack(alignment: .leading, spacing: 1) {
                    Text("LinkToClip").font(.title3.bold())
                    Text("رابط واحد ← جودة واحدة ← تنزيل")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
            }

            Text("الصق الرابط، واختار الجودة.")
                .font(.largeTitle.bold())
                .padding(.top, 6)

            Text("يوتيوب · ساوندكلاود · فيسبوك · إنستغرام · تيك توك · إكس — محتوى عام فقط.")
                .font(.subheadline)
                .foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)

            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 8) {
                    ForEach(platforms, id: \.self) { name in
                        Text(name)
                            .font(.caption)
                            .padding(.horizontal, 11)
                            .padding(.vertical, 4)
                            .background(Theme.card, in: Capsule())
                    }
                }
            }
        }
    }

    private var inputCard: some View {
        VStack(spacing: 12) {
            HStack(spacing: 8) {
                Image(systemName: "link")
                    .foregroundStyle(.secondary)
                TextField("https://www.youtube.com/watch?v=...", text: $link)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                    .keyboardType(.URL)
                    .environment(\.layoutDirection, .leftToRight)
                    .multilineTextAlignment(.leading)
                    .submitLabel(.go)
                    .onSubmit(analyze)
            }
            .padding(12)
            .background(Theme.page, in: RoundedRectangle(cornerRadius: 12, style: .continuous))

            HStack(spacing: 10) {
                Button {
                    paste()
                } label: {
                    Label("لصق", systemImage: "doc.on.clipboard")
                }
                .buttonStyle(.bordered)

                Spacer()

                Button(action: analyze) {
                    HStack(spacing: 8) {
                        if isLoading {
                            ProgressView().controlSize(.small)
                        }
                        Text(isLoading ? "جارٍ التحليل…" : "تحليل الرابط")
                    }
                    .frame(maxWidth: 160)
                }
                .buttonStyle(.borderedProminent)
                .disabled(isLoading || link.trimmingCharacters(in: .whitespaces).isEmpty)
            }
        }
        .cardStyle()
    }

    private var notice: some View {
        Text("**قبل ما تنزّل:** التطبيق بيتعامل مع محتوى عام فقط، ومش بيتجاوز DRM أو تسجيل الدخول أو الحجب الجغرافي. استخدمه للمحتوى اللي عندك حق تحميله.")
            .font(.footnote)
            .foregroundStyle(.secondary)
            .padding(.horizontal, 4)
    }

    private func paste() {
        if let text = UIPasteboard.general.string {
            link = text.trimmingCharacters(in: .whitespacesAndNewlines)
        }
    }

    private func analyze() {
        let value = link.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !value.isEmpty else {
            error = "الصق رابطًا أولًا."
            return
        }
        error = nil
        isLoading = true
        Task {
            do {
                let result = try await client.analyze(link: value)
                await MainActor.run {
                    analysis = result
                    isLoading = false
                    showResult = true
                }
            } catch {
                await MainActor.run {
                    self.error = error.localizedDescription
                    isLoading = false
                }
            }
        }
    }
}

#Preview {
    HomeView()
        .environment(\.layoutDirection, .rightToLeft)
}
