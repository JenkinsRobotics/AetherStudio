// Composite the existing product artwork with a vector server badge.
// Original branding assets are never modified; this is an installed-client mark.
import AppKit
let args = CommandLine.arguments
 guard args.count == 3, let original = NSImage(contentsOfFile: args[1]) else { exit(1) }
let side: CGFloat = 1024
let image = NSImage(size: NSSize(width: side, height: side))
image.lockFocus()
original.draw(in: NSRect(x: 0, y: 0, width: side, height: side))
let border = NSBezierPath(roundedRect: NSRect(x: 640, y: 32, width: 352, height: 352), xRadius: 86, yRadius: 86)
NSColor.white.setFill(); border.fill()
let badge = NSBezierPath(roundedRect: NSRect(x: 656, y: 48, width: 320, height: 320), xRadius: 72, yRadius: 72)
NSColor(srgbRed: 0.12, green: 0.23, blue: 0.32, alpha: 1).setFill(); badge.fill()
for y: CGFloat in [103, 185, 267] {
    let server = NSBezierPath(roundedRect: NSRect(x: 708, y: y, width: 216, height: 54), xRadius: 12, yRadius: 12)
    NSColor.white.setFill(); server.fill()
    NSColor(srgbRed: 0.12, green: 0.23, blue: 0.32, alpha: 1).setFill()
    NSBezierPath(ovalIn: NSRect(x: 728, y: y + 17, width: 20, height: 20)).fill()
    NSBezierPath(rect: NSRect(x: 780, y: y + 23, width: 117, height: 8)).fill()
}
image.unlockFocus()
guard let data=image.tiffRepresentation, let bitmap=NSBitmapImageRep(data:data), let png=bitmap.representation(using:.png,properties:[:]) else {exit(2)}
try png.write(to:URL(fileURLWithPath:args[2]))
