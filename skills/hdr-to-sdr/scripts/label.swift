import AppKit
let a = CommandLine.arguments // out, then pairs img label
var imgs: [(NSImage,String)] = []; var i = 2
while i+1 < a.count { imgs.append((NSImage(contentsOfFile: a[i])!, a[i+1])); i += 2 }
let w = 540, h = 960, W = w*imgs.count
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: h, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.saveGraphicsState(); NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
for (k,(im,t)) in imgs.enumerated() {
  im.draw(in: NSRect(x: k*w, y: 0, width: w, height: h))
  NSColor.black.withAlphaComponent(0.75).setFill(); NSRect(x: k*w, y: h-70, width: w, height: 70).fill()
  (t as NSString).draw(at: NSPoint(x: k*w+16, y: h-52), withAttributes: [.font: NSFont.boldSystemFont(ofSize: 28), .foregroundColor: NSColor.white])
}
NSGraphicsContext.restoreGraphicsState()
try! rep.representation(using: .jpeg, properties: [.compressionFactor: 0.85])!.write(to: URL(fileURLWithPath: a[1]))
