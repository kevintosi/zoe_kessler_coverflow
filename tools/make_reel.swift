// Cuts a fast "rip reel" from the site's own media, using only macOS frameworks.
//   swift tools/make_reel.swift tools/reel.txt media/covers/reel.mp4
// The cut list (tools/reel.txt) has one shot per line:
//   v <video path> <start seconds> <length seconds> [zoom]   a slice of a clip;
//       zoom (e.g. 1.36) crops away black bars built into a letterboxed film
//   i <image path> <length seconds>                   a still, with a slow push-in
// Lines starting with # are ignored. Every shot is cropped to fill 1280x720.
import AVFoundation
import CoreGraphics
import Foundation
import ImageIO

let W = 1280, H = 720, FPS = 30.0
let args = CommandLine.arguments
guard args.count >= 3 else { print("usage: make_reel cutlist.txt out.mp4"); exit(1) }
let lines = try! String(contentsOfFile: args[1], encoding: .utf8)
    .split(separator: "\n").map { $0.trimmingCharacters(in: .whitespaces) }
    .filter { !$0.isEmpty && !$0.hasPrefix("#") }

let outURL = URL(fileURLWithPath: args[2])
try? FileManager.default.removeItem(at: outURL)
let writer = try! AVAssetWriter(outputURL: outURL, fileType: .mp4)
writer.shouldOptimizeForNetworkUse = true   // index at the front: plays sooner, reads cleanly in browsers
let input = AVAssetWriterInput(mediaType: .video, outputSettings: [
    AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: W, AVVideoHeightKey: H,
    AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 1_800_000,
                                      AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel],
])
input.expectsMediaDataInRealTime = false
let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32ARGB,
    kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H,
])
writer.add(input)
writer.startWriting()
writer.startSession(atSourceTime: .zero)
let space = CGColorSpaceCreateDeviceRGB()
var frameNo = 0

// draw `img` to fill the frame (centre crop), zoomed by `zoom` (1 = just fills)
func emit(_ img: CGImage, zoom: Double) {
    var pb: CVPixelBuffer?
    CVPixelBufferPoolCreatePixelBuffer(nil, adaptor.pixelBufferPool!, &pb)
    guard let buf = pb else { return }
    CVPixelBufferLockBaseAddress(buf, [])
    let ctx = CGContext(data: CVPixelBufferGetBaseAddress(buf), width: W, height: H, bitsPerComponent: 8,
                        bytesPerRow: CVPixelBufferGetBytesPerRow(buf), space: space,
                        bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue)!
    ctx.setFillColor(CGColor(red: 0, green: 0, blue: 0, alpha: 1)); ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
    ctx.interpolationQuality = .high
    let s = max(Double(W) / Double(img.width), Double(H) / Double(img.height)) * zoom
    let dw = Double(img.width) * s, dh = Double(img.height) * s
    ctx.draw(img, in: CGRect(x: (Double(W) - dw) / 2, y: (Double(H) - dh) / 2, width: dw, height: dh))
    CVPixelBufferUnlockBaseAddress(buf, [])
    while !input.isReadyForMoreMediaData { usleep(2000) }
    adaptor.append(buf, withPresentationTime: CMTime(value: CMTimeValue(frameNo), timescale: CMTimeScale(FPS)))
    frameNo += 1
}

for line in lines {
    let p = line.split(separator: " ").map(String.init)
    if p[0] == "v", p.count >= 4, let start = Double(p[2]), let len = Double(p[3]) {
        let asset = AVURLAsset(url: URL(fileURLWithPath: p[1]))
        let gen = AVAssetImageGenerator(asset: asset)
        gen.appliesPreferredTrackTransform = true
        gen.requestedTimeToleranceBefore = .zero; gen.requestedTimeToleranceAfter = .zero
        gen.maximumSize = CGSize(width: 1600, height: 1600)
        let n = max(1, Int((len * FPS).rounded()))
        let zoom = p.count >= 5 ? (Double(p[4]) ?? 1.0) : 1.0
        var last: CGImage?
        for k in 0..<n {
            let t = CMTime(seconds: start + Double(k) / FPS, preferredTimescale: 600)
            if let img = try? gen.copyCGImage(at: t, actualTime: nil) { last = img }
            if let img = last { emit(img, zoom: zoom) }
        }
        if last == nil { print("!! no frames from \(p[1])") }
    } else if p[0] == "i", p.count >= 3, let len = Double(p[2]),
              let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: p[1]) as CFURL, nil),
              let img = CGImageSourceCreateThumbnailAtIndex(src, 0, [
                  kCGImageSourceCreateThumbnailFromImageAlways: true,
                  kCGImageSourceThumbnailMaxPixelSize: 2000,
                  kCGImageSourceCreateThumbnailWithTransform: true] as CFDictionary) {
        let n = max(1, Int((len * FPS).rounded()))
        for k in 0..<n { emit(img, zoom: 1.0 + 0.06 * Double(k) / Double(max(1, n - 1))) }
    } else {
        print("!! skipped: \(line)")
    }
}

input.markAsFinished()
writer.endSession(atSourceTime: CMTime(value: CMTimeValue(frameNo), timescale: CMTimeScale(FPS)))
let done = DispatchSemaphore(value: 0)
writer.finishWriting { done.signal() }
done.wait()
if writer.status != .completed { print("failed: \(String(describing: writer.error))"); exit(1) }
print("ok \(frameNo) frames, \(String(format: "%.1f", Double(frameNo) / FPS))s")
