// Converts an animated GIF into a small looping H.264 MP4 using only macOS's
// built-in frameworks (no ffmpeg needed).
//   swift tools/gif2mp4.swift in.gif out.mp4 [maxWidth]
// Keeps each frame's timing; scales down to maxWidth (default 1200) if wider.
import AVFoundation
import CoreGraphics
import Foundation
import ImageIO

let args = CommandLine.arguments
guard args.count >= 3 else { print("usage: gif2mp4 in.gif out.mp4 [maxWidth]"); exit(1) }
let inURL = URL(fileURLWithPath: args[1]), outURL = URL(fileURLWithPath: args[2])
let maxWidth = args.count > 3 ? Int(args[3]) ?? 1200 : 1200

guard let src = CGImageSourceCreateWithURL(inURL as CFURL, nil) else { print("can't read gif"); exit(1) }
let count = CGImageSourceGetCount(src)
guard count > 0, let first = CGImageSourceCreateImageAtIndex(src, 0, nil) else { print("no frames"); exit(1) }

// even dimensions, scaled to maxWidth
let scale = min(1.0, Double(maxWidth) / Double(first.width))
let w = Int(Double(first.width) * scale) / 2 * 2, h = Int(Double(first.height) * scale) / 2 * 2

func delay(_ i: Int) -> Double {
    let props = CGImageSourceCopyPropertiesAtIndex(src, i, nil) as? [CFString: Any]
    let gif = props?[kCGImagePropertyGIFDictionary] as? [CFString: Any]
    let d = (gif?[kCGImagePropertyGIFUnclampedDelayTime] as? Double) ?? (gif?[kCGImagePropertyGIFDelayTime] as? Double) ?? 0.1
    return d < 0.02 ? 0.1 : d   // browsers treat tiny delays as 0.1s
}

try? FileManager.default.removeItem(at: outURL)
let writer = try! AVAssetWriter(outputURL: outURL, fileType: .mp4)
let input = AVAssetWriterInput(mediaType: .video, outputSettings: [
    AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: w, AVVideoHeightKey: h,
    AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: max(500_000, w * h * 3 / 2),
                                      AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel],
])
input.expectsMediaDataInRealTime = false
let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32ARGB, kCVPixelBufferWidthKey as String: w, kCVPixelBufferHeightKey as String: h,
])
writer.add(input)
writer.startWriting()
writer.startSession(atSourceTime: .zero)

// GIF frames can be partial updates, so draw each onto a running canvas
let space = CGColorSpaceCreateDeviceRGB()
let canvas = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: space,
                       bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue)!
canvas.setFillColor(CGColor(red: 0, green: 0, blue: 0, alpha: 1)); canvas.fill(CGRect(x: 0, y: 0, width: w, height: h))
var t = 0.0
for i in 0..<count {
    guard let frame = CGImageSourceCreateImageAtIndex(src, i, nil) else { continue }
    canvas.draw(frame, in: CGRect(x: 0, y: 0, width: w, height: h))
    guard let img = canvas.makeImage() else { continue }
    var pb: CVPixelBuffer?
    CVPixelBufferPoolCreatePixelBuffer(nil, adaptor.pixelBufferPool!, &pb)
    guard let buf = pb else { continue }
    CVPixelBufferLockBaseAddress(buf, [])
    let ctx = CGContext(data: CVPixelBufferGetBaseAddress(buf), width: w, height: h, bitsPerComponent: 8,
                        bytesPerRow: CVPixelBufferGetBytesPerRow(buf), space: space,
                        bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue)!
    ctx.draw(img, in: CGRect(x: 0, y: 0, width: w, height: h))
    CVPixelBufferUnlockBaseAddress(buf, [])
    while !input.isReadyForMoreMediaData { usleep(2000) }
    adaptor.append(buf, withPresentationTime: CMTime(seconds: t, preferredTimescale: 600))
    t += delay(i)
}
input.markAsFinished()
writer.endSession(atSourceTime: CMTime(seconds: t, preferredTimescale: 600))
let done = DispatchSemaphore(value: 0)
writer.finishWriting { done.signal() }
done.wait()
if writer.status != .completed { print("failed: \(String(describing: writer.error))"); exit(1) }
print("ok \(count) frames, \(String(format: "%.1f", t))s, \(w)x\(h)")
