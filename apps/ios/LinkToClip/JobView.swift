import SwiftUI

struct JobView: View {
    let jobID: String
    let client: APIClient

    @State private var job: Job?
    @State private var error: String?
    @State private var isCancelling = false
    @Environment(\.openURL) private var openURL

    var body: some View {
        VStack(spacing: 18) {
            statusIcon
            if let job {
                Text(job.title.isEmpty ? (job.filename.isEmpty ? "تحميل" : job.filename) : job.title)
                    .font(.headline)
                    .multilineTextAlignment(.center)
                    .lineLimit(2)

                Text(job.stage.isEmpty ? job.status : job.stage)
                    .font(.subheadline)
                    .foregroundStyle(job.status == "failed" ? Theme.danger : Color.secondary)

                ProgressView(value: max(0, min(1, job.progress)))
                    .tint(job.status == "failed" ? Theme.danger : Theme.brand)

                HStack(spacing: 14) {
                    Text("\(Int((job.progress * 100).rounded()))%")
                        .font(.footnote.monospacedDigit())
                    if job.downloadedBytes > 0 {
                        Text(ByteCountFormatter.string(fromByteCount: Int64(job.downloadedBytes), countStyle: .file))
                            .font(.footnote.monospacedDigit())
                            .foregroundStyle(.secondary)
                    }
                    if job.status == "downloading", job.speed > 0 {
                        Text(speedText(job.speed))
                            .font(.footnote.monospacedDigit())
                            .foregroundStyle(.secondary)
                    }
                }

                if job.status == "downloading", let eta = job.eta, eta > 0 {
                    Text("الوقت المتبقي حوالي \(etaText(eta))")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }

                if job.status == "failed", !job.error.isEmpty {
                    Text(job.error)
                        .font(.footnote)
                        .foregroundStyle(Theme.danger)
                        .multilineTextAlignment(.center)
                }

                if job.status == "done" {
                    VStack(spacing: 10) {
                        Button(action: openFile) {
                            Label("تحميل الملف", systemImage: "arrow.down.circle.fill")
                                .frame(maxWidth: .infinity)
                        }
                        .buttonStyle(.borderedProminent)

                        if let url = client.fileURL(for: job) {
                            ShareLink(item: url) {
                                Label("مشاركة الرابط", systemImage: "square.and.arrow.up")
                            }
                            .font(.footnote)
                        }

                        Text("هيفتح Safari وينزّل الملف في تطبيق Files.")
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                    }
                    .padding(.top, 6)
                }

                if job.isActive {
                    Button(role: .destructive) {
                        cancel()
                    } label: {
                        if isCancelling {
                            ProgressView()
                        } else {
                            Text("إلغاء التحميل")
                        }
                    }
                    .buttonStyle(.bordered)
                    .disabled(isCancelling)
                }
            } else if let error {
                Text(error)
                    .font(.footnote)
                    .foregroundStyle(Theme.danger)
                    .multilineTextAlignment(.center)
            } else {
                ProgressView("جارٍ بدء التحميل…")
            }
        }
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Theme.page.ignoresSafeArea())
        .navigationTitle("التحميل")
        .navigationBarTitleDisplayMode(.inline)
        .task { await poll() }
    }

    private var statusIcon: some View {
        ZStack {
            Circle()
                .fill(iconTint.opacity(0.14))
                .frame(width: 84, height: 84)
            Image(systemName: iconName)
                .font(.system(size: 34, weight: .semibold))
                .foregroundStyle(iconTint)
        }
        .padding(.top, 8)
    }

    private var iconName: String {
        switch job?.status {
        case "done": return "checkmark"
        case "failed": return "exclamationmark.triangle"
        case "cancelled": return "xmark"
        default: return "arrow.down"
        }
    }

    private var iconTint: Color {
        switch job?.status {
        case "done": return Theme.success
        case "failed", "cancelled": return Theme.danger
        default: return Theme.brand
        }
    }

    private func poll() async {
        while !Task.isCancelled {
            do {
                let fresh = try await client.job(id: jobID)
                await MainActor.run {
                    job = fresh
                    error = nil
                }
                if fresh.isFinished { return }
            } catch {
                await MainActor.run { self.error = error.localizedDescription }
                return
            }
            try? await Task.sleep(nanoseconds: 1_500_000_000)
        }
    }

    private func cancel() {
        isCancelling = true
        Task {
            try? await client.cancel(id: jobID)
            await MainActor.run { isCancelling = false }
        }
    }

    private func openFile() {
        guard let job, let url = client.fileURL(for: job) else { return }
        openURL(url)
    }

    private func speedText(_ speed: Double) -> String {
        ByteCountFormatter.string(fromByteCount: Int64(speed), countStyle: .file) + "/ث"
    }

    private func etaText(_ seconds: Int) -> String {
        let minutes = seconds / 60
        let rest = seconds % 60
        return minutes > 0 ? "\(minutes) د \(rest) ث" : "\(rest) ث"
    }
}
