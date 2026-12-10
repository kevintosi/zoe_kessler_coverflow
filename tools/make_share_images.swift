// Draws the link-preview card (media/share.jpg, 1200x630) and the app/tab icons
// (apple-touch-icon.png 180px, favicon-32.png) with macOS's built-in graphics.
//   swift tools/make_share_images.swift
import AppKit

func render(_ w: Int, _ h: Int, _ draw: (CGContext) -> Void) -> NSBitmapImageRep {
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h, bitsPerSample: 8,
                               samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                               colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    draw(NSGraphicsContext.current!.cgContext)
    NSGraphicsContext.restoreGraphicsState()
    return rep
}
func text(_ s: String, size: CGFloat, weight: NSFont.Weight, color: NSColor, kern: CGFloat) -> NSAttributedString {
    NSAttributedString(string: s, attributes: [.font: NSFont.systemFont(ofSize: size, weight: weight),
                                               .foregroundColor: color, .kern: kern])
}
func save(_ rep: NSBitmapImageRep, _ path: String, _ type: NSBitmapImageRep.FileType) {
    let props: [NSBitmapImageRep.PropertyKey: Any] = type == .jpeg ? [.compressionFactor: 0.85] : [:]
    try! rep.representation(using: type, properties: props)!.write(to: URL(fileURLWithPath: path))
    print("wrote \(path)")
}
let white = NSColor(white: 0.95, alpha: 1), grey = NSColor(white: 0.62, alpha: 1)

// ---- link preview card: photo booth strip on the left, name on the right ----
let strip = NSImage(contentsOfFile: "media/about/photobooth-strip.webp")!
let card = render(1200, 630) { cg in
    cg.setFillColor(NSColor.black.cgColor); cg.fill(CGRect(x: 0, y: 0, width: 1200, height: 630))
    // strip, tilted like on the About page, running off the top and bottom edges
    cg.saveGState()
    cg.translateBy(x: 250, y: 315); cg.rotate(by: 2.5 * .pi / 180)
    let sh: CGFloat = 900, sw = sh * strip.size.width / strip.size.height
    cg.setShadow(offset: CGSize(width: 0, height: -20), blur: 50, color: NSColor(white: 0, alpha: 0.8).cgColor)
    strip.draw(in: CGRect(x: -sw / 2, y: -sh / 2 + 120, width: sw, height: sh))
    cg.restoreGState()
    text("ZOE KESSLER", size: 76, weight: .bold, color: white, kern: 9).draw(at: CGPoint(x: 480, y: 330))
    text("Executive Creative Director", size: 34, weight: .semibold, color: white, kern: 0).draw(at: CGPoint(x: 482, y: 262))
    text("Creative Leader  ·  Writer & Art Director", size: 28, weight: .regular, color: grey, kern: 0).draw(at: CGPoint(x: 482, y: 218))
    text("ZOE-KESSLER.COM", size: 18, weight: .semibold, color: grey, kern: 4).draw(at: CGPoint(x: 484, y: 120))
}
save(card, "media/share.jpg", .jpeg)

// ---- icon: white "ZK" on black, used for the tab and phone home screens ----
func icon(_ px: Int) -> NSBitmapImageRep {
    render(px, px) { cg in
        let s = CGFloat(px)
        cg.setFillColor(NSColor.black.cgColor); cg.fill(CGRect(x: 0, y: 0, width: s, height: s))
        let t = text("ZK", size: s * 0.46, weight: .bold, color: white, kern: s * 0.02)
        let b = t.size()
        t.draw(at: CGPoint(x: (s - b.width) / 2 + s * 0.01, y: (s - b.height) / 2))
    }
}
save(icon(180), "apple-touch-icon.png", .png)
save(icon(32), "favicon-32.png", .png)
