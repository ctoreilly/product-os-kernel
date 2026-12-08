// The work board's menu bar count.
//
// Every 10 seconds it reads the board's /api/summary on this Mac and shows the number waiting on
// the person, the same number as "Needs you, N waiting" on the rail. Its drop-down lists each counted
// ask in the board's words with its kind and marks, Stops work first; the sessions working now; any
// failed run; and the full board. Each line opens through the link the board's own button carries.
// When the board stops answering, or stops reading the Claude app, it reads "Board stopped" in place
// of the count within two minutes. It never notifies.
//
// It writes only under $POS_DATA/projects/work-board/live/ (POS_DATA defaults to ~/POS-Data): a lock and
// a status file per port, and a short log. It reads nothing but the summary.
//
//   --port N        the board's port (default 8795, or WORK_BOARD_PORT); a test points it at 8805
//   --dump          read once, print the drop-down's lines with each one's link, and quit
//   --snapshot P    open the drop-down once, save a picture of it to P (a .png), and quit
//
// Build: ./build.sh in this folder (swiftc from the Mac's own command line tools).

import AppKit
import Foundation

// MARK: - Settings

let args = CommandLine.arguments
func argValue(_ name: String) -> String? {
    guard let i = args.firstIndex(of: name), i + 1 < args.count else { return nil }
    return args[i + 1]
}
let port = Int(argValue("--port") ?? ProcessInfo.processInfo.environment["WORK_BOARD_PORT"] ?? "") ?? 8795
let dumpMode = args.contains("--dump")
let snapshotPath = argValue("--snapshot")
let pollSeconds: TimeInterval = 10
// "Board stopped" within two minutes of the board going quiet. Reads land every 10 seconds, so
// 110 seconds of silence is caught by the read at 110 to 120 seconds, never later than two minutes.
let stoppedAfter: TimeInterval = 110
let summaryURL = URL(string: "http://127.0.0.1:\(port)/api/summary")!
let boardURL = URL(string: "http://127.0.0.1:\(port)/")!
// The same store the board writes to: $POS_DATA, else ~/POS-Data (config.py on the board's side).
let posData: URL = {
    if let p = ProcessInfo.processInfo.environment["POS_DATA"], !p.isEmpty {
        return URL(fileURLWithPath: (p as NSString).expandingTildeInPath)
    }
    return FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("POS-Data")
}()
let liveDir = posData.appendingPathComponent("projects/work-board/live")
let statusFile = liveDir.appendingPathComponent("menubar-\(port).json")
let logFile = liveDir.appendingPathComponent("menubar.log")
let lockFile = liveDir.appendingPathComponent("menubar-\(port).lock")

// MARK: - What the board sends

struct Ask: Decodable {
    let id: String?
    let kind: String?
    let kindLabel: String
    let stops: Bool
    let quick: Bool
    let subject: String
    let title: String
    let `where`: String
    let since: Double
    let link: String
    let opens: String
}
struct Working: Decodable {
    let title: String
    let note: String
    let onSubagent: Bool
    let since: Double
    let `where`: String
    let link: String
}
struct FailedRun: Decodable {
    let name: String
    let state: String
    let stage: String
    let started: Double
    let dealtWith: Bool
    let link: String
}
/// A project, process or deliverable header with its rows, as Needs you groups them.
struct Group<T: Decodable>: Decodable {
    let key: String
    let name: String
    let kind: String        // Project, Process, Deliverable; empty for Outside a project
    let meta: String        // "2 waiting, stops work", "1 working"
    let link: String        // its card on the board
    let items: [T]
}
struct Summary: Decodable {
    let waiting: Int
    let working: Int
    let stops: Int
    let listed: Int
    let items: [Ask]
    let workingNow: [Working]
    let failedRuns: [FailedRun]
    let waitingGroups: [Group<Ask>]
    let workingGroups: [Group<Working>]
    let failedGroups: [Group<FailedRun>]
    let readAt: Double
    let now: Double
}

enum BoardState {
    case starting
    case ok(Summary)
    case stopped(String)
}

// MARK: - Words and times, as the page has them

func date(_ ms: Double) -> Date { Date(timeIntervalSince1970: ms / 1000) }
func formatted(_ d: Date, _ format: String) -> String {
    let f = DateFormatter()
    f.locale = Locale(identifier: "en_GB")
    f.dateFormat = format
    return f.string(from: d)
}
/// WB.short: 18:52 today, Fri 15:12 this week, 23 Nov before that.
func short(_ ms: Double) -> String {
    guard ms > 0 else { return "" }
    let d = date(ms)
    if Calendar.current.isDateInToday(d) { return formatted(d, "HH:mm") }
    if Date().timeIntervalSince(d) < 6 * 86400 { return formatted(d, "EEE HH:mm") }
    return formatted(d, "d MMM")
}
/// WB.dur: under a minute, 12 min, 2 h 5 min.
func dur(_ seconds: TimeInterval) -> String {
    let m = max(0, Int(seconds / 60))
    if m < 1 { return "under a minute" }
    if m < 60 { return "\(m) min" }
    return "\(m / 60) h" + (m % 60 > 0 ? " \(m % 60) min" : "")
}
func clip(_ s: String, _ n: Int) -> String {
    let t = s.replacingOccurrences(of: "\n", with: " ").trimmingCharacters(in: .whitespaces)
    return t.count <= n ? t : String(t.prefix(n - 1)).trimmingCharacters(in: .whitespaces) + "…"
}
func plural(_ n: Int, _ one: String, _ many: String? = nil) -> String { "\(n) " + (n == 1 ? one : (many ?? one + "s")) }

// The board's state colours (index.html :root, palette C) for a dark menu, a darker shade for a light one.
func tone(_ dark: UInt32, _ light: UInt32) -> NSColor {
    func rgb(_ v: UInt32) -> NSColor {
        NSColor(srgbRed: CGFloat((v >> 16) & 255) / 255, green: CGFloat((v >> 8) & 255) / 255, blue: CGFloat(v & 255) / 255, alpha: 1)
    }
    return NSColor(name: nil) { a in a.bestMatch(from: [.darkAqua, .aqua]) == .darkAqua ? rgb(dark) : rgb(light) }
}
let colours: [String: NSColor] = [
    "decide": tone(0xFDBA74, 0xC2410C), "review": tone(0xD8B4FE, 0x7E22CE), "step": tone(0xFDE047, 0xA16207),
    "stalled": tone(0xFCA5A5, 0xB91C1C), "failed": tone(0xFCA5A5, 0xB91C1C), "working": tone(0x5EEAD4, 0x0F766E),
    "stops": tone(0xFB923C, 0xC2410C), "quick": NSColor.secondaryLabelColor,
]

// MARK: - The drop-down's lines, one list for the menu and for --dump

struct Row {
    let lead: String          // the kind, as the board's row leads
    let colour: String        // a key in colours
    let marks: [String]       // Stops work, Quick yes
    let text: String          // the one-line subject
    let sub: String           // the session and when
    let link: URL?
}
enum Entry {
    case header(String, String)
    case note(String)
    case section(String)
    case group(String, String, URL?)   // name, kind and count, its card
    case row(Row)
    case separator
    case openBoard
    case quit
}

func entries(_ state: BoardState) -> [Entry] {
    var out: [Entry] = []
    switch state {
    case .starting:
        out.append(.header("Reading the board…", "Asking 127.0.0.1:\(port)"))
    case .stopped(let why):
        out.append(.header("Board stopped", why))
        out.append(.note("Ask Claude to run work-board-diagnose."))
    case .ok(let s):
        let head = plural(s.waiting, "waiting on you", "waiting on you") + (s.stops > 0 ? ", \(s.stops) stop" + (s.stops == 1 ? "s" : "") + " work" : "")
        out.append(.header(head, plural(s.working, "working", "working") + " · Read at " + short(s.readAt)))
        if s.listed != s.waiting { out.append(.note("This list holds \(s.listed); the board counts \(s.waiting). Open the full board.")) }
        out.append(.separator)
        // Each section lists its rows under the project, process or deliverable they belong to, as Needs you does.
        func header<T>(_ g: Group<T>) -> Entry { .group(g.name, [g.kind, g.meta].filter { !$0.isEmpty }.joined(separator: " · "), URL(string: g.link)) }
        if s.waitingGroups.isEmpty { out.append(.note("Nothing needs you right now.")) }
        else {
            out.append(.section("Waiting on you"))
            for g in s.waitingGroups {
                out.append(header(g))
                for a in g.items {
                    let marks = (a.stops ? ["Stops work"] : []) + (a.quick ? ["Quick yes"] : [])
                    let sub = [clip(a.title, 60), short(a.since)].filter { !$0.isEmpty }.joined(separator: " · ")
                    out.append(.row(Row(lead: a.kindLabel, colour: a.kind ?? "decide", marks: marks, text: clip(a.subject, 78), sub: sub, link: URL(string: a.link))))
                }
            }
        }
        if !s.workingGroups.isEmpty {
            out.append(.section("Working now"))
            for g in s.workingGroups {
                out.append(header(g))
                for w in g.items {
                    let note = w.note.isEmpty ? (w.onSubagent ? "Running for " : "Working for ") + dur(Date().timeIntervalSince(date(w.since))) : w.note
                    out.append(.row(Row(lead: w.onSubagent ? "On its subagent" : "Working", colour: "working", marks: [], text: clip(w.title, 78), sub: clip(note, 72), link: URL(string: w.link))))
                }
            }
        }
        if !s.failedGroups.isEmpty {
            out.append(.section("Failed runs"))
            for g in s.failedGroups {
                out.append(header(g))
                for r in g.items {
                    let sub = [clip(r.stage, 64), "ran " + short(r.started), r.dealtWith ? "marked done for now" : ""].filter { !$0.isEmpty }.joined(separator: " · ")
                    let lead = r.state == "stalled" ? "Stalled" : r.state == "stopped" ? "Stopped" : "Failed"
                    out.append(.row(Row(lead: lead, colour: "failed", marks: [], text: clip(r.name, 78), sub: sub, link: URL(string: r.link))))
                }
            }
        }
    }
    out.append(.separator)
    out.append(.openBoard)
    out.append(.separator)
    out.append(.quit)
    return out
}

func statusTitle(_ state: BoardState) -> String {
    let tag = port == 8795 ? "" : "\(port): "
    switch state {
    case .starting: return tag + "…"
    case .stopped: return tag + "Board stopped"
    case .ok(let s): return tag + String(s.waiting)
    }
}

// MARK: - Reading the board

func parse(_ data: Data?, _ response: URLResponse?) -> Summary? {
    guard let data = data, (response as? HTTPURLResponse)?.statusCode == 200 else { return nil }
    return try? JSONDecoder().decode(Summary.self, from: data)
}
let session: URLSession = {
    let c = URLSessionConfiguration.ephemeral
    c.timeoutIntervalForRequest = 8
    c.requestCachePolicy = .reloadIgnoringLocalCacheData
    return URLSession(configuration: c)
}()

func log(_ line: String) {
    let text = formatted(Date(), "yyyy-MM-dd HH:mm:ss") + " [\(port)] " + line + "\n"
    try? FileManager.default.createDirectory(at: liveDir, withIntermediateDirectories: true)
    if let attrs = try? FileManager.default.attributesOfItem(atPath: logFile.path), let n = attrs[.size] as? Int, n > 200_000 {
        try? FileManager.default.removeItem(at: logFile)
    }
    if let h = try? FileHandle(forWritingTo: logFile) {
        h.seekToEndOfFile(); h.write(text.data(using: .utf8)!); try? h.close()
    } else {
        try? text.data(using: .utf8)!.write(to: logFile)
    }
}

// MARK: - --dump: the drop-down as text, links included

func dump() -> Int32 {
    let done = DispatchSemaphore(value: 0)
    var result: Summary?
    session.dataTask(with: summaryURL) { d, r, _ in result = parse(d, r); done.signal() }.resume()
    done.wait()
    let state: BoardState = result.map { .ok($0) } ?? .stopped("The board on port \(port) didn't answer.")
    print("Menu bar title: " + statusTitle(state))
    for e in entries(state) {
        switch e {
        case .header(let a, let b): print("[header] \(a) | \(b) | link: \(boardURL.absoluteString)#/needs")
        case .note(let t): print("[note] \(t)")
        case .section(let t): print("[section] \(t)")
        case .group(let n, let m, let l): print("  [group] \(n) | \(m) | link: \(l?.absoluteString ?? "NONE")")
        case .row(let r): print("    [item] \(r.lead)\(r.marks.map { " · " + $0 }.joined()) · \(r.text) | \(r.sub) | link: \(r.link?.absoluteString ?? "NONE")")
        case .separator: print("[---]")
        case .openBoard: print("[item] Open the full board | link: \(boardURL.absoluteString)")
        case .quit: print("[item] Quit the work board count")
        }
    }
    return result == nil ? 1 : 0
}

// MARK: - The menu bar item

final class Controller: NSObject, NSMenuDelegate {
    let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
    let menu = NSMenu()
    var state: BoardState = .starting
    var lastAnswer = Date()          // since launch, until the first answer
    var lastRead: Date?
    var inFlight = false
    var snapshotDone = false

    override init() {
        super.init()
        menu.delegate = self
        menu.autoenablesItems = false
        item.menu = menu
        item.button?.imagePosition = .imageLeading
        show()
        let t = Timer(timeInterval: pollSeconds, repeats: true) { [weak self] _ in self?.poll() }
        RunLoop.main.add(t, forMode: .common)   // keeps reading while the drop-down is open
        NSWorkspace.shared.notificationCenter.addObserver(forName: NSWorkspace.didWakeNotification, object: nil, queue: .main) { [weak self] _ in self?.poll() }
        log("started, reading \(summaryURL.absoluteString)")
        poll()
    }

    func poll() {
        if inFlight { return }
        inFlight = true
        session.dataTask(with: summaryURL) { d, r, _ in
            let s = parse(d, r)
            DispatchQueue.main.async { self.inFlight = false; self.take(s) }
        }.resume()
    }

    func take(_ s: Summary?) {
        let was = statusTitle(state), wasStopped: Bool = { if case .stopped = state { return true }; return false }()
        let now = Date()
        if let s = s {
            lastAnswer = now
            lastRead = date(s.readAt)
            let behind = (s.now - s.readAt) / 1000
            state = behind >= stoppedAfter ? .stopped("The board hasn’t read the Claude app since \(short(s.readAt)).") : .ok(s)
        } else if now.timeIntervalSince(lastAnswer) >= stoppedAfter - 1 {   // a read that fails at its 110th second counts
            state = .stopped("The board hasn’t answered since \(formatted(lastAnswer, "HH:mm")).")
        }   // inside two minutes the last count stands
        let isStopped: Bool = { if case .stopped = state { return true }; return false }()
        if isStopped != wasStopped { log(isStopped ? "Board stopped" : "board answering again") }
        if statusTitle(state) != was { show() }
        writeStatus()
        if let path = snapshotPath, !snapshotDone, case .ok = state {
            snapshotDone = true
            DispatchQueue.main.asyncAfter(deadline: .now() + 1) { self.snapshot(to: path) }
        }
    }

    func show() {
        guard let b = item.button else { return }
        let symbol: String
        switch state {
        case .stopped: symbol = "exclamationmark.triangle"
        case .ok(let s): symbol = s.waiting > 0 ? "tray.full" : "tray"
        case .starting: symbol = "tray"
        }
        b.image = NSImage(systemSymbolName: symbol, accessibilityDescription: nil)
        b.image?.isTemplate = true
        b.title = " " + statusTitle(state)
        switch state {
        case .ok(let s): b.setAccessibilityLabel("Work board: \(s.waiting) waiting on you, \(s.working) working")
        case .stopped: b.setAccessibilityLabel("Work board: board stopped")
        case .starting: b.setAccessibilityLabel("Work board: reading")
        }
    }

    func writeStatus() {
        var st = "starting", waiting: Int? = nil, listed: Int? = nil, links: Int? = nil
        switch state {
        case .ok(let s): st = "ok"; waiting = s.waiting; listed = s.listed
            links = s.items.filter { URL(string: $0.link) != nil }.count
        case .stopped: st = "stopped"
        case .starting: break
        }
        let o: [String: Any?] = ["port": port, "pid": Int(getpid()), "title": statusTitle(state), "state": st, "waiting": waiting,
                                 "listed": listed, "itemsWithLink": links, "checkedAt": formatted(Date(), "yyyy-MM-dd HH:mm:ss"),
                                 "lastAnswer": formatted(lastAnswer, "yyyy-MM-dd HH:mm:ss"),
                                 "lastRead": lastRead.map { formatted($0, "yyyy-MM-dd HH:mm:ss") }]
        if let data = try? JSONSerialization.data(withJSONObject: o.compactMapValues { $0 }, options: [.prettyPrinted, .sortedKeys]) {
            try? data.write(to: statusFile, options: .atomic)
        }
    }

    // The drop-down is drawn when it opens, from the latest read.
    func menuNeedsUpdate(_ menu: NSMenu) {
        menu.removeAllItems()
        for e in entries(state) { menu.addItem(menuItem(e)) }
    }

    func menuItem(_ e: Entry) -> NSMenuItem {
        switch e {
        case .header(let a, let b):   // opens Needs you, where the count comes from
            let m = NSMenuItem(title: a, action: #selector(open(_:)), keyEquivalent: "")
            m.target = self
            m.representedObject = URL(string: "#/needs", relativeTo: boardURL)?.absoluteURL
            let t = NSMutableAttributedString(string: a, attributes: [.font: NSFont.systemFont(ofSize: 13, weight: .semibold), .foregroundColor: NSColor.labelColor])
            t.append(NSAttributedString(string: "\n" + b, attributes: [.font: NSFont.systemFont(ofSize: 11), .foregroundColor: NSColor.secondaryLabelColor]))
            m.attributedTitle = t
            return m
        case .note(let t):
            let m = NSMenuItem(title: t, action: nil, keyEquivalent: "")
            m.attributedTitle = NSAttributedString(string: t, attributes: [.font: NSFont.systemFont(ofSize: 12), .foregroundColor: NSColor.secondaryLabelColor])
            m.isEnabled = false
            return m
        case .section(let t):
            return NSMenuItem.sectionHeader(title: t)
        case .group(let name, let meta, let link):   // opens the card, as the group's name does on Needs you
            let m = NSMenuItem(title: name, action: #selector(open(_:)), keyEquivalent: "")
            m.target = self
            m.representedObject = link
            m.isEnabled = link != nil
            let t = NSMutableAttributedString(string: name, attributes: [.font: NSFont.systemFont(ofSize: 13, weight: .bold), .foregroundColor: NSColor.labelColor])
            t.append(NSAttributedString(string: "   " + meta, attributes: [.font: NSFont.systemFont(ofSize: 11), .foregroundColor: NSColor.secondaryLabelColor]))
            m.attributedTitle = t
            return m
        case .row(let r):
            let m = NSMenuItem(title: r.lead + " " + r.text, action: #selector(open(_:)), keyEquivalent: "")
            m.target = self
            m.representedObject = r.link
            m.isEnabled = r.link != nil
            let c = colours[r.colour] ?? colours["decide"]!
            let t = NSMutableAttributedString(string: r.lead, attributes: [.font: NSFont.systemFont(ofSize: 13, weight: .semibold), .foregroundColor: c])
            for mk in r.marks {
                t.append(NSAttributedString(string: "  " + mk, attributes: [.font: NSFont.systemFont(ofSize: 11, weight: .bold),
                                                                            .foregroundColor: colours[mk == "Stops work" ? "stops" : "quick"]!]))
            }
            t.append(NSAttributedString(string: "  " + r.text, attributes: [.font: NSFont.systemFont(ofSize: 13), .foregroundColor: NSColor.labelColor]))
            t.append(NSAttributedString(string: "\n" + r.sub, attributes: [.font: NSFont.systemFont(ofSize: 11), .foregroundColor: NSColor.secondaryLabelColor]))
            m.attributedTitle = t
            m.indentationLevel = 1   // under its project's header
            return m
        case .separator:
            return NSMenuItem.separator()
        case .openBoard:
            let m = NSMenuItem(title: "Open the full board", action: #selector(open(_:)), keyEquivalent: "b")
            m.target = self
            m.representedObject = boardURL
            return m
        case .quit:
            let m = NSMenuItem(title: "Quit the work board count", action: #selector(quit), keyEquivalent: "q")
            m.target = self
            return m
        }
    }

    // A session opens in the Claude app through its claude:// link, as the board's Open session does;
    // a board page opens in Chrome where it's installed, otherwise in the default browser.
    @objc func open(_ sender: NSMenuItem) {
        guard let url = sender.representedObject as? URL else { return }
        let chrome = URL(fileURLWithPath: "/Applications/Google Chrome.app")
        if url.scheme == "http", FileManager.default.fileExists(atPath: chrome.path) {
            NSWorkspace.shared.open([url], withApplicationAt: chrome, configuration: NSWorkspace.OpenConfiguration())
        } else {
            NSWorkspace.shared.open(url)
        }
    }

    @objc func quit() {
        log("quit from the menu")
        NSApp.terminate(nil)
    }

    // MARK: --snapshot: a picture of the open drop-down, from this program's own windows (no screen recording needed)

    func snapshot(to path: String) {
        let capture = Timer(timeInterval: 1.5, repeats: false) { _ in
            self.saveOwnWindows(to: path)
            self.menu.cancelTracking()
        }
        RunLoop.main.add(capture, forMode: .common)
        item.button?.performClick(nil)   // returns once the drop-down closes
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { NSApp.terminate(nil) }
    }

    func saveOwnWindows(to path: String) {
        typealias CreateImage = @convention(c) (CGRect, UInt32, UInt32, UInt32) -> Unmanaged<CGImage>?
        guard let info = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] else { log("snapshot: no window list"); return }
        let mine = info.filter { ($0[kCGWindowOwnerPID as String] as? Int) == Int(getpid()) }
        var shots: [(CGRect, CGImage)] = []
        if let h = dlopen("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics", RTLD_NOW), let sym = dlsym(h, "CGWindowListCreateImage") {
            let create = unsafeBitCast(sym, to: CreateImage.self)
            for w in mine {
                guard let id = w[kCGWindowNumber as String] as? Int, let bd = w[kCGWindowBounds as String] as? NSDictionary,
                      let rect = CGRect(dictionaryRepresentation: bd as CFDictionary), rect.width > 2, rect.height > 2 else { continue }
                if let img = create(.null, CGWindowListOption.optionIncludingWindow.rawValue, UInt32(id),
                                    CGWindowImageOption.bestResolution.rawValue | CGWindowImageOption.boundsIgnoreFraming.rawValue)?.takeRetainedValue() {
                    shots.append((rect, img))
                }
            }
        }
        guard !shots.isEmpty else { log("snapshot: no window could be captured"); return }
        let union = shots.reduce(CGRect.null) { $0.union($1.0) }.insetBy(dx: -12, dy: -12)
        let scale = CGFloat(shots[0].1.width) / max(shots[0].0.width, 1)
        let W = Int(union.width * scale), H = Int(union.height * scale)
        guard let ctx = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!,
                                  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return }
        let dark = NSApp.effectiveAppearance.bestMatch(from: [.darkAqua, .aqua]) == .darkAqua
        ctx.setFillColor(dark ? CGColor(gray: 0.12, alpha: 1) : CGColor(gray: 0.93, alpha: 1))
        ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
        for (rect, img) in shots {   // window bounds are top-left based; the context is bottom-left based
            let x = (rect.minX - union.minX) * scale, y = (union.maxY - rect.maxY) * scale
            ctx.draw(img, in: CGRect(x: x, y: y, width: rect.width * scale, height: rect.height * scale))
        }
        guard let out = ctx.makeImage() else { return }
        let rep = NSBitmapImageRep(cgImage: out)
        if let png = rep.representation(using: .png, properties: [:]) {
            try? png.write(to: URL(fileURLWithPath: path))
            log("snapshot saved: \(path) (\(shots.count) windows)")
        }
    }
}

// MARK: - Start

if dumpMode { exit(dump()) }

// One count per port: a second start (a double-click on the app while it runs) leaves the first in place.
try? FileManager.default.createDirectory(at: liveDir, withIntermediateDirectories: true)
let lockFD = open(lockFile.path, O_CREAT | O_RDWR, 0o644)
if snapshotPath == nil && (lockFD < 0 || flock(lockFD, LOCK_EX | LOCK_NB) != 0) {
    print("The work board count for port \(port) is already running.")
    exit(0)
}

let app = NSApplication.shared
app.setActivationPolicy(.accessory)   // a menu bar item only: no Dock icon, no window
let controller = Controller()
app.run()
