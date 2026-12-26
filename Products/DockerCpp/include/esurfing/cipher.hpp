#pragma once
#include <memory>
#include <array>
#include <span>
#include <string>
#include <string_view>
#include <cstdint>

namespace esurfing {
// Candidate identification, not evidence of equivalence with the server's native module.
std::string module_candidate(std::span<const std::uint8_t> module);
class Cipher {
    struct Impl;
    std::unique_ptr<Impl> impl_;
    explicit Cipher(std::unique_ptr<Impl> impl);
public:
    explicit Cipher(std::string_view id);
    Cipher(std::string_view algorithm_id, const std::array<std::uint8_t,48>& key,
           const std::array<std::uint8_t,8>& iv);
    Cipher(std::string_view algorithm_id, const std::array<std::uint8_t,16>& key,
           const std::array<std::uint8_t,16>& iv);
    Cipher(std::string_view algorithm_id, const std::array<std::uint8_t,32>& keys,
           const std::array<std::uint8_t,16>& iv);
    static Cipher with_zuc(std::string_view algorithm_id, const std::array<std::uint8_t,16>& key,
                           const std::array<std::uint8_t,16>& iv);
    ~Cipher();
    Cipher(Cipher&&) noexcept;
    Cipher& operator=(Cipher&&) noexcept;
    Cipher(const Cipher&) = delete;
    Cipher& operator=(const Cipher&) = delete;
    std::string encrypt(std::string_view xml);
    std::string decrypt(std::string_view hex);
    std::string_view algorithm_id() const;
    bool uses_native_xml_profile() const;
};
}
