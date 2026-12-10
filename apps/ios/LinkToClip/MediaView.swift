import SwiftUI

struct MediaView: View {
    let analysis: Analysis
    let client: APIClient

    enum Mode: String, CaseIterable, Identifiable {
        case video
        case audio

        var id: String { rawValue }
        var title: String { self == .video ? "فيديو" : "صوت" }
    }

    @State private var mode: Mode
    @State private var selected: QualityOption?
    @State private var selectedItems: Set<Int>
    @State private var isStarting = false
    @State private var error: String?
    @State private var showJob = false
    @State private var jobID = ""

    init(analysis: Analysis, client: APIClient) {
        self.analysis = analysis
        self.client = client
        let initial: Mode = analysis.video.isEmpty && !analysis.audio.isEmpty ? .audio : .video
        _mode = State(initialValue: initial)
        _selectedItems = State(initialValue: Set(analysis.playlist?.items.map(\.index) ?? []))
    }

    private var availableModes: [Mode] {
        Mode.allCases.filter { !options(for: $0).isEmpty }
    }

    private var options: [QualityOption] {
        options(for: mode)
    }

    private func options(for mode: Mode) -> [QualityOption] {
        mode == .video ? analysis.video : analysis.audio
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                thumbnail

                VStack(alignment: .leading, spacing: 6) {
                    Text(analysis.title)
                        .font(.title3.bold())
                        .fixedSize(horizontal: false, vertical: true)
                    HStack(spacing: 6) {
                        Text(analysis.platformName)
                        if !analysis.durationLabel.isEmpty {
                            Text("·")
                            Text(analysis.durationLabel)
                        }
                        if let playlist = analysis.playlist {
                            Text("·")
                            Text("\(playlist.count) عنصر")
                        }
                    }
                    .font(.caption)
                    .foregroundStyle(.secondary)
                }

                if !analysis.notes.isEmpty {
                    VStack(alignment: .leading, spacing: 4) {
                        ForEach(analysis.notes, id: \.self) { note in
                            Label(note, systemImage: "info.circle")
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                    }
                }

                if let playlist = analysis.playlist {
                    playlistBox(playlist)
                }

                if availableModes.count > 1 {
                    Picker("نوع الملف", selection: $mode) {
                        ForEach(availableModes) { mode in
                            Text(mode.title).tag(mode)
                        }
                    }
                    .pickerStyle(.segmented)
                }

                if options.isEmpty {
                    Text("لا توجد صيغ متاحة لهذا الاختيار.")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                } else {
                    LazyVGrid(
                        columns: [GridItem(.adaptive(minimum: 150), spacing: 10)],
                        spacing: 10
                    ) {
                        ForEach(options) { option in
                            qualityTile(option)
                        }
                    }
                }
            }
            .padding(.horizontal, 18)
            .padding(.top, 10)
            .padding(.bottom, 24)
        }
        .background(Theme.page.ignoresSafeArea())
        .navigationTitle("النتيجة")
        .navigationBarTitleDisplayMode(.inline)
        .safeAreaInset(edge: .bottom) { downloadBar }
        .onAppear(perform: pickBest)
        .onChange(of: mode) { _ in pickBest() }
        .navigationDestination(isPresented: $showJob) {
            JobView(jobID: jobID, client: client)
        }
        .alert("تعذّر بدء التحميل", isPresented: Binding(
            get: { error != nil },
            set: { if !$0 { error = nil } }
        )) {
            Button("حسنًا", role: .cancel) { error = nil }
        } message: {
            Text(error ?? "")
        }
    }

    @ViewBuilder
    private var thumbnail: some View {
        Group {
            if let text = analysis.thumbnail, let url = URL(string: text) {
                AsyncImage(url: url) { phase in
                    switch phase {
                    case .success(let image):
                        image.resizable().aspectRatio(contentMode: .fill)
                    case .failure:
                        placeholder
                    default:
                        ZStack {
                            Theme.card
                            ProgressView()
                        }
                    }
                }
            } else {
                placeholder
            }
        }
        .frame(maxWidth: .infinity)
        .frame(height: 190)
        .clipShape(RoundedRectangle(cornerRadius: 16, style: .continuous))
    }

    private var placeholder: some View {
        ZStack {
            Theme.card
            Image(systemName: "photo")
                .font(.largeTitle)
                .foregroundStyle(.tertiary)
        }
    }

    private func qualityTile(_ option: QualityOption) -> some View {
        let isSelected = selected?.key == option.key
        return Button {
            selected = option
        } label: {
            VStack(alignment: .leading, spacing: 5) {
                HStack(spacing: 6) {
                    if isSelected {
                        Image(systemName: "checkmark.circle.fill")
                            .foregroundStyle(Theme.brand)
                    }
                    Text(option.label)
                        .font(.subheadline.weight(.semibold))
                        .foregroundStyle(.primary)
                    Spacer(minLength: 0)
                }
                if option.best {
                    Text("الأفضل")
                        .font(.caption2.bold())
                        .padding(.horizontal, 7)
                        .padding(.vertical, 1)
                        .background(Theme.accent, in: Capsule())
                        .foregroundStyle(.black)
                }
                if !option.detail.isEmpty {
                    Text(option.detail)
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                        .lineLimit(2)
                }
                if !option.sizeText.isEmpty {
                    Text(option.sizeText)
                        .font(.caption2.weight(.semibold))
                        .foregroundStyle(Theme.brand)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(12)
            .background(Theme.card, in: RoundedRectangle(cornerRadius: 14, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: 14, style: .continuous)
                    .stroke(isSelected ? Theme.brand : Color.clear, lineWidth: 1.6)
            )
        }
        .buttonStyle(.plain)
    }

    private func playlistBox(_ playlist: Playlist) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text(playlist.title)
                    .font(.subheadline.weight(.semibold))
                    .lineLimit(1)
                Spacer()
                Button("الكل") { selectedItems = Set(playlist.items.map(\.index)) }
                    .font(.caption)
                Button("لا شيء") { selectedItems.removeAll() }
                    .font(.caption)
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 10)

            ForEach(playlist.items) { item in
                Button {
                    if selectedItems.contains(item.index) {
                        selectedItems.remove(item.index)
                    } else {
                        selectedItems.insert(item.index)
                    }
                } label: {
                    HStack(spacing: 10) {
                        Image(systemName: selectedItems.contains(item.index) ? "checkmark.square.fill" : "square")
                            .foregroundStyle(selectedItems.contains(item.index) ? Theme.brand : Color.secondary)
                        Text(String(item.index))
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                            .frame(minWidth: 22)
                        Text(item.title)
                            .font(.caption)
                            .foregroundStyle(.primary)
                            .lineLimit(1)
                        Spacer(minLength: 4)
                        if !item.durationLabel.isEmpty {
                            Text(item.durationLabel)
                                .font(.caption2)
                                .foregroundStyle(.secondary)
                        }
                    }
                    .padding(.horizontal, 12)
                    .padding(.vertical, 9)
                }
                .buttonStyle(.plain)
                Divider().padding(.leading, 12)
            }
        }
        .background(Theme.card, in: RoundedRectangle(cornerRadius: 14, style: .continuous))
    }

    private var downloadBar: some View {
        VStack(spacing: 0) {
            Divider()
            HStack(spacing: 12) {
                VStack(alignment: .leading, spacing: 2) {
                    Text(selected.map { "\(mode.title) · \($0.label)" } ?? "لم تختر جودة بعد")
                        .font(.subheadline.weight(.semibold))
                    if let selected, !selected.sizeText.isEmpty {
                        Text(selected.sizeText)
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    } else if analysis.playlist != nil {
                        Text("\(selectedItems.count) عنصر مختار")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                }
                Spacer()
                Button(action: start) {
                    if isStarting {
                        ProgressView()
                    } else {
                        Label("ابدأ التحميل", systemImage: "arrow.down.circle.fill")
                    }
                }
                .buttonStyle(.borderedProminent)
                .disabled(
                    selected == nil
                        || isStarting
                        || (analysis.playlist != nil && selectedItems.isEmpty)
                )
            }
            .padding(.horizontal, 18)
            .padding(.vertical, 10)
        }
        .background(.bar)
    }

    private func pickBest() {
        let pool = options
        selected = pool.last(where: { $0.best }) ?? pool.last
    }

    private func start() {
        guard let selected else { return }
        isStarting = true
        Task {
            do {
                let job = try await client.startDownload(
                    analysis: analysis,
                    mode: mode.rawValue,
                    quality: selected,
                    items: analysis.playlist != nil ? selectedItems.sorted() : nil
                )
                await MainActor.run {
                    jobID = job.id
                    isStarting = false
                    showJob = true
                }
            } catch {
                await MainActor.run {
                    self.error = error.localizedDescription
                    isStarting = false
                }
            }
        }
    }
}
