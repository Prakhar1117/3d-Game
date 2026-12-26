// Copyright Nova Pulse Project. All Rights Reserved.
// Standalone C++20 security core (zero UE header dependencies so it compiles & tests directly with g++/MSVC).

#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <string>
#include <string_view>
#include <vector>
#include <optional>
#include <algorithm>
#include <type_traits>

namespace NovaSecurity
{
	using Digest32 = std::array<uint8_t, 32>;

	inline constexpr uint32_t kSaveMagic = 0x5350564Eu; // "NVPS" little-endian
	inline constexpr uint16_t kSaveVersion = 1;
	inline constexpr size_t   kMaxSavePayloadBytes = 2u * 1024u * 1024u; // 2 MiB hard limit
	inline constexpr size_t   kSaveHeaderBytes = 4 + 2 + 2 + 16 + 4; // magic + ver + flags + nonce + len
	inline constexpr size_t   kMaxModFilePathLen = 200;

	/** Constant-time byte array comparison to prevent timing side-channel attacks. */
	inline bool ConstantTimeEqual(const uint8_t* A, const uint8_t* B, size_t Len) noexcept
	{
		uint8_t Diff = 0;
		for (size_t i = 0; i < Len; ++i)
		{
			Diff |= static_cast<uint8_t>(A[i] ^ B[i]);
		}
		return Diff == 0;
	}

	inline uint32_t RotR32(uint32_t Value, uint32_t Bits) noexcept
	{
		return (Value >> Bits) | (Value << (32u - Bits));
	}

	/** FIPS 180-4 SHA-256 implementation. */
	class Sha256
	{
	public:
		Sha256() noexcept { Reset(); }

		void Reset() noexcept
		{
			State = {
				0x6a09e667u, 0xbb67ae85u, 0x3c6ef372u, 0xa54ff53au,
				0x510e527fu, 0x9b05688cu, 0x1f83d9abu, 0x5be0cd19u
			};
			BitLength = 0;
			BufferLen = 0;
		}

		void Update(const uint8_t* Data, size_t Len) noexcept
		{
			for (size_t i = 0; i < Len; ++i)
			{
				Buffer[BufferLen++] = Data[i];
				if (BufferLen == 64)
				{
					Transform(Buffer.data());
					BitLength += 512;
					BufferLen = 0;
				}
			}
		}

		void Update(std::string_view Text) noexcept
		{
			Update(reinterpret_cast<const uint8_t*>(Text.data()), Text.size());
		}

		Digest32 Finalize() noexcept
		{
			uint64_t TotalBits = BitLength + static_cast<uint64_t>(BufferLen) * 8u;
			Buffer[BufferLen++] = 0x80u;
			if (BufferLen > 56)
			{
				while (BufferLen < 64) Buffer[BufferLen++] = 0;
				Transform(Buffer.data());
				BufferLen = 0;
			}
			while (BufferLen < 56) Buffer[BufferLen++] = 0;
			for (int i = 7; i >= 0; --i)
			{
				Buffer[BufferLen++] = static_cast<uint8_t>((TotalBits >> (i * 8)) & 0xFFu);
			}
			Transform(Buffer.data());

			Digest32 Out{};
			for (size_t i = 0; i < 8; ++i)
			{
				Out[i * 4 + 0] = static_cast<uint8_t>((State[i] >> 24) & 0xFFu);
				Out[i * 4 + 1] = static_cast<uint8_t>((State[i] >> 16) & 0xFFu);
				Out[i * 4 + 2] = static_cast<uint8_t>((State[i] >> 8) & 0xFFu);
				Out[i * 4 + 3] = static_cast<uint8_t>(State[i] & 0xFFu);
			}
			return Out;
		}

		static Digest32 Hash(const uint8_t* Data, size_t Len) noexcept
		{
			Sha256 H;
			H.Update(Data, Len);
			return H.Finalize();
		}

		static std::string ToHex(const Digest32& D)
		{
			static constexpr char kHex[] = "0123456789abcdef";
			std::string Out;
			Out.reserve(64);
			for (uint8_t B : D)
			{
				Out.push_back(kHex[(B >> 4) & 0xFu]);
				Out.push_back(kHex[B & 0xFu]);
			}
			return Out;
		}

	private:
		void Transform(const uint8_t* Block) noexcept
		{
			static constexpr std::array<uint32_t, 64> K = {
				0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
				0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
				0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau,
				0x983e5152u,0xa831c66du,0xb00327c8u,0xbf597fc7u,0xc6e00bf3u,0xd5a79147u,0x06ca6351u,0x14292967u,
				0x27b70a85u,0x2e1b2138u,0x4d2c6dfcu,0x53380d13u,0x650a7354u,0x766a0abbu,0x81c2c92eu,0x92722c85u,
				0xa2bfe8a1u,0xa81a664bu,0xc24b8b70u,0xc76c51a3u,0xd192e819u,0xd6990624u,0xf40e3585u,0x106aa070u,
				0x19a4c116u,0x1e376c08u,0x2748774cu,0x34b0bcb5u,0x391c0cb3u,0x4ed8aa4au,0x5b9cca4fu,0x682e6ff3u,
				0x748f82eeu,0x78a5636fu,0x84c87814u,0x8cc70208u,0x90befffau,0xa4506cebu,0xbef9a3f7u,0xc67178f2u
			};

			std::array<uint32_t, 64> W{};
			for (size_t i = 0; i < 16; ++i)
			{
				W[i] = (static_cast<uint32_t>(Block[i * 4 + 0]) << 24) |
				       (static_cast<uint32_t>(Block[i * 4 + 1]) << 16) |
				       (static_cast<uint32_t>(Block[i * 4 + 2]) << 8)  |
				       (static_cast<uint32_t>(Block[i * 4 + 3]));
			}
			for (size_t i = 16; i < 64; ++i)
			{
				const uint32_t S0 = RotR32(W[i - 15], 7) ^ RotR32(W[i - 15], 18) ^ (W[i - 15] >> 3);
				const uint32_t S1 = RotR32(W[i - 2], 17) ^ RotR32(W[i - 2], 19) ^ (W[i - 2] >> 10);
				W[i] = W[i - 16] + S0 + W[i - 7] + S1;
			}

			uint32_t a = State[0], b = State[1], c = State[2], d = State[3];
			uint32_t e = State[4], f = State[5], g = State[6], h = State[7];

			for (size_t i = 0; i < 64; ++i)
			{
				const uint32_t S1 = RotR32(e, 6) ^ RotR32(e, 11) ^ RotR32(e, 25);
				const uint32_t Ch = (e & f) ^ ((~e) & g);
				const uint32_t Temp1 = h + S1 + Ch + K[i] + W[i];
				const uint32_t S0 = RotR32(a, 2) ^ RotR32(a, 13) ^ RotR32(a, 22);
				const uint32_t Maj = (a & b) ^ (a & c) ^ (b & c);
				const uint32_t Temp2 = S0 + Maj;

				h = g; g = f; f = e; e = d + Temp1;
				d = c; c = b; b = a; a = Temp1 + Temp2;
			}

			State[0] += a; State[1] += b; State[2] += c; State[3] += d;
			State[4] += e; State[5] += f; State[6] += g; State[7] += h;
		}

		std::array<uint32_t, 8> State{};
		std::array<uint8_t, 64> Buffer{};
		uint64_t BitLength = 0;
		size_t BufferLen = 0;
	};

	/** RFC 2104 HMAC-SHA256. */
	inline Digest32 HmacSha256(
		const uint8_t* Key, size_t KeyLen,
		const uint8_t* Data, size_t DataLen) noexcept
	{
		std::array<uint8_t, 64> KeyBlock{};
		if (KeyLen > 64)
		{
			const Digest32 Hashed = Sha256::Hash(Key, KeyLen);
			std::memcpy(KeyBlock.data(), Hashed.data(), Hashed.size());
		}
		else if (KeyLen > 0)
		{
			std::memcpy(KeyBlock.data(), Key, KeyLen);
		}

		std::array<uint8_t, 64> IPad{};
		std::array<uint8_t, 64> OPad{};
		for (size_t i = 0; i < 64; ++i)
		{
			IPad[i] = static_cast<uint8_t>(KeyBlock[i] ^ 0x36u);
			OPad[i] = static_cast<uint8_t>(KeyBlock[i] ^ 0x5cu);
		}

		Sha256 Inner;
		Inner.Update(IPad.data(), IPad.size());
		if (DataLen > 0) Inner.Update(Data, DataLen);
		const Digest32 InnerHash = Inner.Finalize();

		Sha256 Outer;
		Outer.Update(OPad.data(), OPad.size());
		Outer.Update(InnerHash.data(), InnerHash.size());
		return Outer.Finalize();
	}

	/**
	 * Lightweight stream cipher XOR pad derived from HMAC-SHA256(key, nonce || counter).
	 * NOTE: On Windows Shipping builds, the master key is additionally wrapped via OS DPAPI.
	 */
	inline void ApplyKeystream(
		const std::array<uint8_t, 32>& Key,
		const std::array<uint8_t, 16>& Nonce,
		uint8_t* Buffer, size_t Len) noexcept
	{
		size_t Offset = 0;
		uint32_t Counter = 0;
		while (Offset < Len)
		{
			uint8_t BlockInput[20];
			std::memcpy(BlockInput, Nonce.data(), 16);
			BlockInput[16] = static_cast<uint8_t>((Counter >> 24) & 0xFFu);
			BlockInput[17] = static_cast<uint8_t>((Counter >> 16) & 0xFFu);
			BlockInput[18] = static_cast<uint8_t>((Counter >> 8) & 0xFFu);
			BlockInput[19] = static_cast<uint8_t>(Counter & 0xFFu);
			const Digest32 Pad = HmacSha256(Key.data(), Key.size(), BlockInput, sizeof(BlockInput));
			const size_t Chunk = std::min<size_t>(Pad.size(), Len - Offset);
			for (size_t i = 0; i < Chunk; ++i)
			{
				Buffer[Offset + i] ^= Pad[i];
			}
			Offset += Chunk;
			++Counter;
		}
	}

	/**
	 * Encodes an authenticated encrypted save envelope:
	 * [magic:4][version:2][flags:2][nonce:16][payloadLen:4][ciphertext:N][hmac-sha256:32]
	 */
	inline std::optional<std::vector<uint8_t>> SealSaveEnvelope(
		const std::vector<uint8_t>& PlainPayload,
		const std::array<uint8_t, 32>& Key,
		const std::array<uint8_t, 16>& Nonce)
	{
		if (PlainPayload.size() > kMaxSavePayloadBytes)
		{
			return std::nullopt;
		}

		std::vector<uint8_t> Out;
		Out.reserve(kSaveHeaderBytes + PlainPayload.size() + 32);

		auto AppendLE32 = [&Out](uint32_t V)
		{
			Out.push_back(static_cast<uint8_t>(V & 0xFFu));
			Out.push_back(static_cast<uint8_t>((V >> 8) & 0xFFu));
			Out.push_back(static_cast<uint8_t>((V >> 16) & 0xFFu));
			Out.push_back(static_cast<uint8_t>((V >> 24) & 0xFFu));
		};
		auto AppendLE16 = [&Out](uint16_t V)
		{
			Out.push_back(static_cast<uint8_t>(V & 0xFFu));
			Out.push_back(static_cast<uint8_t>((V >> 8) & 0xFFu));
		};

		AppendLE32(kSaveMagic);
		AppendLE16(kSaveVersion);
		AppendLE16(0u);
		Out.insert(Out.end(), Nonce.begin(), Nonce.end());
		AppendLE32(static_cast<uint32_t>(PlainPayload.size()));

		const size_t CipherOffset = Out.size();
		Out.insert(Out.end(), PlainPayload.begin(), PlainPayload.end());
		if (!PlainPayload.empty())
		{
			ApplyKeystream(Key, Nonce, Out.data() + CipherOffset, PlainPayload.size());
		}

		const Digest32 Tag = HmacSha256(Key.data(), Key.size(), Out.data(), Out.size());
		Out.insert(Out.end(), Tag.begin(), Tag.end());
		return Out;
	}

	/** Verifies HMAC-SHA256 in constant time, enforces strict bounds, and decrypts. */
	inline std::optional<std::vector<uint8_t>> OpenSaveEnvelope(
		const std::vector<uint8_t>& Envelope,
		const std::array<uint8_t, 32>& Key)
	{
		if (Envelope.size() < kSaveHeaderBytes + 32)
		{
			return std::nullopt;
		}

		const size_t SignedLen = Envelope.size() - 32;
		const Digest32 ExpectedTag = HmacSha256(Key.data(), Key.size(), Envelope.data(), SignedLen);
		if (!ConstantTimeEqual(ExpectedTag.data(), Envelope.data() + SignedLen, 32))
		{
			return std::nullopt;
		}

		auto ReadLE32 = [&Envelope](size_t Off) -> uint32_t
		{
			return static_cast<uint32_t>(Envelope[Off]) |
			       (static_cast<uint32_t>(Envelope[Off + 1]) << 8) |
			       (static_cast<uint32_t>(Envelope[Off + 2]) << 16) |
			       (static_cast<uint32_t>(Envelope[Off + 3]) << 24);
		};
		auto ReadLE16 = [&Envelope](size_t Off) -> uint16_t
		{
			return static_cast<uint16_t>(Envelope[Off]) |
			       static_cast<uint16_t>(static_cast<uint16_t>(Envelope[Off + 1]) << 8);
		};

		if (ReadLE32(0) != kSaveMagic || ReadLE16(4) != kSaveVersion)
		{
			return std::nullopt;
		}

		std::array<uint8_t, 16> Nonce{};
		std::memcpy(Nonce.data(), Envelope.data() + 8, 16);

		const uint32_t PayloadLen = ReadLE32(24);
		if (PayloadLen > kMaxSavePayloadBytes || kSaveHeaderBytes + PayloadLen != SignedLen)
		{
			return std::nullopt;
		}

		std::vector<uint8_t> Plain(Envelope.begin() + static_cast<std::ptrdiff_t>(kSaveHeaderBytes),
		                           Envelope.begin() + static_cast<std::ptrdiff_t>(SignedLen));
		if (!Plain.empty())
		{
			ApplyKeystream(Key, Nonce, Plain.data(), Plain.size());
		}
		return Plain;
	}

	/**
	 * Strictly sanitizes user-supplied text (player name, save label, mod display title).
	 * Strips control chars, angle brackets, quotes, and caps length.
	 */
	inline std::string SanitizeDisplayText(std::string_view Input, size_t MaxLen = 32)
	{
		std::string Clean;
		Clean.reserve(std::min(Input.size(), MaxLen));
		for (unsigned char C : Input)
		{
			if (Clean.size() >= MaxLen) break;
			if (C < 0x20 || C == 0x7F) continue;
			if (C == '<' || C == '>' || C == '"' || C == '\'' || C == '\\' || C == '{' || C == '}') continue;
			Clean.push_back(static_cast<char>(C));
		}
		return Clean;
	}

	/** Rejects absolute paths, drive letters, backslashes-traversal, null bytes, and '..' segments. */
	inline bool IsSafeRelativeAssetPath(std::string_view Path) noexcept
	{
		if (Path.empty() || Path.size() > kMaxModFilePathLen) return false;
		if (Path.front() == '/' || Path.front() == '\\') return false;
		if (Path.find(':') != std::string_view::npos) return false;
		if (Path.find('\0') != std::string_view::npos) return false;

		size_t Start = 0;
		while (Start <= Path.size())
		{
			size_t End = Path.find_first_of("/\\", Start);
			std::string_view Seg = (End == std::string_view::npos)
				? Path.substr(Start)
				: Path.substr(Start, End - Start);
			if (Seg == ".." || Seg == ".")
			{
				return false;
			}
			if (End == std::string_view::npos) break;
			Start = End + 1;
		}
		return true;
	}

	/**
	 * Obfuscated numeric wrapper with checksum to deter casual Cheat Engine memory scans.
	 * Not a substitute for server-side validation in online multiplayer.
	 */
	template <typename T>
	class ProtectedValue
	{
		static_assert(std::is_same_v<T, int32_t> || std::is_same_v<T, uint32_t> || std::is_same_v<T, float>,
		              "ProtectedValue supports int32_t, uint32_t, and float");

	public:
		explicit ProtectedValue(T InitialValue = T{}, uint32_t Seed = 0xA5C39F17u) noexcept
			: Mask(Seed ^ 0x5A3C7E21u)
		{
			Set(InitialValue);
		}

		void Set(T Value) noexcept
		{
			uint32_t Raw = 0;
			std::memcpy(&Raw, &Value, sizeof(uint32_t));
			Encoded = Raw ^ Mask;
			Checksum = ComputeChecksum(Encoded, Mask);
		}

		bool TryGet(T& OutValue) const noexcept
		{
			if (ComputeChecksum(Encoded, Mask) != Checksum)
			{
				return false;
			}
			const uint32_t Raw = Encoded ^ Mask;
			std::memcpy(&OutValue, &Raw, sizeof(uint32_t));
			return true;
		}

		bool IsTampered() const noexcept
		{
			return ComputeChecksum(Encoded, Mask) != Checksum;
		}

		/** Simulates external memory tamper only for unit tests. */
		void DebugCorruptRawBitsForTest(uint32_t FlipMask) noexcept
		{
			Encoded ^= FlipMask;
		}

	private:
		static uint32_t ComputeChecksum(uint32_t Enc, uint32_t M) noexcept
		{
			return RotR32(Enc ^ 0x9E3779B9u, 7) + (M * 0x85EBCA6Bu);
		}

		uint32_t Mask = 0;
		uint32_t Encoded = 0;
		uint32_t Checksum = 0;
	};
}
