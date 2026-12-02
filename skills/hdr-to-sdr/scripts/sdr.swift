import AVFoundation
// Apple's own HDR to SDR: export through a video composition whose colour is Rec.709.
let a = CommandLine.arguments
let src = URL(fileURLWithPath: a[1]), dst = URL(fileURLWithPath: a[2])
let preset = a.count > 3 ? a[3] : AVAssetExportPresetAppleProRes422LPCM
let asset = AVURLAsset(url: src)
let sem = DispatchSemaphore(value: 0)
Task {
  do {
    let comp = try await AVMutableVideoComposition.videoComposition(withPropertiesOf: asset)
    comp.colorPrimaries = AVVideoColorPrimaries_ITU_R_709_2
    comp.colorTransferFunction = AVVideoTransferFunction_ITU_R_709_2
    comp.colorYCbCrMatrix = AVVideoYCbCrMatrix_ITU_R_709_2
    guard let ex = AVAssetExportSession(asset: asset, presetName: preset) else { print("no session"); exit(2) }
    ex.videoComposition = comp
    try? FileManager.default.removeItem(at: dst)
    try await ex.export(to: dst, as: .mov)
    print("ok", dst.path)
  } catch { print("ERR", error); exit(1) }
  sem.signal()
}
sem.wait()
