#include "Security/NovaCryptoCore.h"

#include <cassert>
#include <iostream>
#include <string>
#include <vector>
#include <array>

static void TestSha256Vectors()
{
    using NovaSecurity::Sha256;
    const auto Empty = Sha256::ToHex(Sha256::Hash(nullptr, 0));
    assert(Empty == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");

    const std::string Abc = "abc";
    const auto AbcHash = Sha256::ToHex(Sha256::Hash(reinterpret_cast<const uint8_t*>(Abc.data()), Abc.size()));
    assert(AbcHash == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
}

static void TestHmacRfc4231Case2()
{
    const std::string Key = "Jefe";
    const std::string Msg = "what do ya want for nothing?";
    const auto Mac = NovaSecurity::Sha256::ToHex(NovaSecurity::HmacSha256(
        reinterpret_cast<const uint8_t*>(Key.data()), Key.size(),
        reinterpret_cast<const uint8_t*>(Msg.data()), Msg.size()));
    assert(Mac == "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843");
}

static void TestSaveEnvelopeRoundTripAndTamper()
{
    std::array<uint8_t, 32> Key{};
    std::array<uint8_t, 16> Nonce{};
    for (size_t i = 0; i < Key.size(); ++i) Key[i] = static_cast<uint8_t>(i * 7 + 3);
    for (size_t i = 0; i < Nonce.size(); ++i) Nonce[i] = static_cast<uint8_t>(i * 11 + 1);

    const std::string Json = R"({"playerName":"Kai","credits":12500,"squadSlot":1})";
    const std::vector<uint8_t> Plain(Json.begin(), Json.end());

    const auto Sealed = NovaSecurity::SealSaveEnvelope(Plain, Key, Nonce);
    assert(Sealed.has_value());

    const auto Opened = NovaSecurity::OpenSaveEnvelope(*Sealed, Key);
    assert(Opened.has_value());
    assert(*Opened == Plain);

    // Flip 1 byte in ciphertext -> HMAC must reject!
    auto Tampered = *Sealed;
    Tampered[NovaSecurity::kSaveHeaderBytes + 2] ^= 0x01u;
    assert(!NovaSecurity::OpenSaveEnvelope(Tampered, Key).has_value());

    // Wrong key -> must reject!
    auto WrongKey = Key;
    WrongKey[0] ^= 0xFFu;
    assert(!NovaSecurity::OpenSaveEnvelope(*Sealed, WrongKey).has_value());

    // Truncated envelope -> must reject!
    auto ShortEnv = *Sealed;
    ShortEnv.resize(16);
    assert(!NovaSecurity::OpenSaveEnvelope(ShortEnv, Key).has_value());
}

static void TestSanitizationAndPaths()
{
    const std::string Dirty = "Kai<script>alert('x')</script>\n\t";
    const std::string Clean = NovaSecurity::SanitizeDisplayText(Dirty, 32);
    assert(Clean.find('<') == std::string::npos);
    assert(Clean.find('>') == std::string::npos);
    assert(Clean.find('\'') == std::string::npos);
    assert(Clean.find('\n') == std::string::npos);

    assert(NovaSecurity::IsSafeRelativeAssetPath("Characters/Kai/DA_Kai.uasset"));
    assert(!NovaSecurity::IsSafeRelativeAssetPath("../Secrets/key.pem"));
    assert(!NovaSecurity::IsSafeRelativeAssetPath("Characters/../../Windows/System32/cmd.exe"));
    assert(!NovaSecurity::IsSafeRelativeAssetPath("/etc/passwd"));
    assert(!NovaSecurity::IsSafeRelativeAssetPath("C:\\Windows\\win.ini"));
}

static void TestProtectedValue()
{
    NovaSecurity::ProtectedValue<int32_t> Credits(500);
    int32_t Out = 0;
    assert(Credits.TryGet(Out) && Out == 500);
    assert(!Credits.IsTampered());

    Credits.Set(9999);
    assert(Credits.TryGet(Out) && Out == 9999);

    Credits.DebugCorruptRawBitsForTest(0x00040000u);
    assert(Credits.IsTampered());
    assert(!Credits.TryGet(Out));
}

int main()
{
    TestSha256Vectors();
    TestHmacRfc4231Case2();
    TestSaveEnvelopeRoundTripAndTamper();
    TestSanitizationAndPaths();
    TestProtectedValue();
    std::cout << "ALL NovaCryptoCore C++20 SECURITY TESTS PASSED!\n";
    return 0;
}
