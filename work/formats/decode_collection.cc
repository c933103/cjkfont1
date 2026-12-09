// Verify a locally built WOFF2 collection against a known-size source TTC.
#include <woff2/decode.h>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>

int main(int argc, char** argv) {
    if (argc != 4) return 1;
    std::ifstream in(argv[1], std::ios::binary);
    std::ifstream source(argv[2], std::ios::binary | std::ios::ate);
    if (!in || !source || source.tellg() <= 0) return 2;
    const size_t source_size = static_cast<size_t>(source.tellg());
    std::vector<uint8_t> buffer((std::istreambuf_iterator<char>(in)), {});
    std::string decoded;
    woff2::WOFF2StringOut output(&decoded);
    output.SetMaxSize(source_size + source_size / 4 + 65536);
    if (!woff2::ConvertWOFF2ToTTF(buffer.data(), buffer.size(), &output)) return 3;
    std::ofstream file(argv[3], std::ios::binary);
    file.write(decoded.data(), output.Size());
    return file ? 0 : 4;
}
