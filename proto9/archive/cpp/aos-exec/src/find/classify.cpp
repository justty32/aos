// classify.cpp：【find】實際的檔 → 種類（說明見 find.hpp）。
//
// 順序（§ 18 ②「有 argv 這個 key＝inst 單子，其餘照 KISS」；10-21 晚 § 6 一路往下）：
//   有 +x 又像程式（is_program：開頭 #! 或 ELF，或整份不是 JSON）＝可執行檔（帶 #/＝EntryBad）。其餘當 JSON 讀（第一行 #! 跳過；
//   不是 JSON＝EntryBad；#/ 指不到＝EntryMissing）。11-10 two-machines：/mnt/c（drvfs 沒 metadata）每個檔都是 0777，光看 +x 會把
//   JSON 入口當程式跑，所以 +x 只是「能 exec」的條件、種類看內容；ext4 上結果不變（+x 的純 JSON 本來就跑不起來）。
//   沒 argv 的物件＝資料夾：進去那一刻 $AOS_ENTRY 是 `.env`＝照做（`.env` 那格當入口、不當環境設定）；否則先套它的 `.env` key、
//   旗標蓋回，再照當下的 $AOS_ENTRY 取那格（沒有＝EntryBad），又是沒 argv 的物件就一路往下（挑的時候不解 $ref，走的是那棵樹）。
//   取到：字串＝轉向（交給下一跳）、非空陣列＝argv；物件（有 argv）＝inst 單子＝EntryBad（proto9 不收）；其他＝EntryBad。
//   繞圈：這條轉向鏈走過的（檔, 指標）再走到＝EntryBad。
#include "find/find.hpp"

#include "env/env.hpp"
#include "util/files.hpp"

#include <cerrno>
#include <cstring>

#include <fcntl.h>
#include <unistd.h>

namespace aos::exec {

bool is_program(int dirfd, const std::string& file) {
    if (faccessat(dirfd, file.c_str(), X_OK, 0) != 0) {
        return false;
    }
    char head[4] = {0, 0, 0, 0};
    ssize_t n = 0;
    int fd = openat(dirfd, file.c_str(), O_RDONLY | O_CLOEXEC);
    if (fd >= 0) {
        n = read(fd, head, sizeof head);
        close(fd);
    }
    if (n < 0 || fd < 0) {
        return true;   // 讀不了：交給 exec 去說為什麼（照舊）
    }
    if (n >= 2 && head[0] == '#' && head[1] == '!') {
        return true;
    }
    if (n == 4 && head[0] == 0x7f && head[1] == 'E' && head[2] == 'L' && head[3] == 'F') {
        return true;
    }
    int err = 0;
    std::optional<std::string> text = read_file(file, err, dirfd);
    if (!text) {
        return true;
    }
    return Json::parse(*text, nullptr, false).is_discarded();   // 是 JSON＝不是程式；不是＝沒 #! 的腳本，照舊交 sh
}

static Json read_doc(const aos::Dir& dir, const std::string& name, const std::string& file) {
    int err = 0;
    std::optional<std::string> text = read_file(name, err, dir.fd);
    if (!text) {
        throw Error{code::EntryBad, "cannot read entry: " + file + " (" + std::strerror(err) + ")"};
    }
    if (text->starts_with("#!")) {
        size_t nl = text->find('\n');
        if (nl == std::string::npos) {
            text->clear();
        } else {
            text->erase(0, nl);
        }
    }
    Json doc = Json::parse(*text, nullptr, false);
    if (doc.is_discarded()) {
        throw Error{code::EntryBad, "bad entry: not executable (+x) and not JSON: " + file};
    }
    return doc;
}

Classified classify(const aos::Dir& dir, const std::string& name, const std::string& file, const std::string& pointer,
                    Chain& chain, const Layer& layer) {
    std::string spec = file;
    if (!pointer.empty()) {
        spec += "#" + pointer;
    }
    Classified out;
    if (is_program(dir.fd, name)) {
        if (!pointer.empty()) {
            throw Error{code::EntryBad, "bad entry: an executable cannot take #/: " + spec};
        }
        out.kind = Kind::Executable;
        return out;
    }
    Chain::Key key{dir.id, aos::id_at(dir.fd, name), pointer, file};
    for (const Chain::Key& k : chain.keys) {
        // 11-30 審過一輪後：同一個資料夾裡的同一個檔（身分，不比字面）＋同一個指標。硬連結到別的資料夾不算（相對路徑意思不同）
        bool same = k.file.ok && key.file.ok ? k.dir == key.dir && k.file == key.file : k.shown == key.shown;
        if (same && k.pointer == pointer) {
            std::string loop;
            for (const Chain::Key& s : chain.keys) {
                loop += s.shown + "#" + s.pointer + " → ";
            }
            throw Error{code::EntryBad, "bad entry: redirect loop: " + loop + file + "#" + pointer};
        }
    }
    chain.keys.push_back(key);

    Json doc = read_doc(dir, name, file);
    if (!pointer.empty()) {
        try {
            doc = doc.at(Json::json_pointer(pointer));
        } catch (const nlohmann::json::exception&) {
            throw Error{code::EntryMissing, "entry not found: " + file + "#" + pointer + " (pointer not found)"};
        }
    }
    out.at = pointer;
    while (doc.is_object() && !doc.contains("argv")) {
        std::string here = file;
        if (!out.at.empty()) {
            here += "#" + out.at;
        }
        if (entry_name() != ".env" && doc.contains(".env")) {
            std::vector<std::string> env_at = aos::pointer_tokens(out.at);   // .env 那一格在檔裡的位置（#./、#../ 從這裡算，11-13）
            env_at.push_back(".env");
            out.names = json_env(doc[".env"], here, aos::RefBase{".", name, env_at}, layer.dotenv_override);   // 只留最後讀的那一份（10-21 ideas § 7）
            out.read_env = true;
            layer.apply();
        }
        std::string name = entry_name();
        if (!doc.contains(name)) {
            throw Error{code::EntryBad, "bad entry: " + here + " is a JSON object without argv and has no " + name};
        }
        Json next = doc[name];
        doc = next;
        out.at += "/" + aos::token_of(name);   // JSON pointer 的一段（~ → ~0、/ → ~1；aos-directive）
    }
    if (doc.is_string()) {
        out.kind = Kind::Redirect;
    } else if (doc.is_object()) {   // proto9（使用者 11-25）：入口先只收可執行檔與 argv 陣列
        std::string here = file;
        if (!out.at.empty()) {
            here += "#" + out.at;
        }
        throw Error{code::EntryBad, "bad entry: " + here + " is an inst sheet (a JSON object with argv); inst sheets are not supported in proto9"};
    } else if (doc.is_array() && !doc.empty()) {
        out.kind = Kind::Argv;
    } else {
        std::string here = file;
        if (!out.at.empty()) {
            here += "#" + out.at;
        }
        throw Error{code::EntryBad, "bad entry: " + here + " is not an argv array or a path"};
    }
    out.doc = doc;
    return out;
}

}  // namespace aos::exec
