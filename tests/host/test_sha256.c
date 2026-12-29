#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "nova/sha256.h"

static void digest_chunks(const char *text, size_t chunk, char output[65])
{
    NovaSha256 context;
    uint8_t digest[32];
    size_t length = strlen(text), offset = 0U;
    nova_sha256_init(&context);
    while (offset < length) {
        size_t count = chunk;
        if (count > length - offset) count = length - offset;
        assert(nova_sha256_update(&context, text + offset, count));
        offset += count;
    }
    assert(nova_sha256_final(&context, digest));
    assert(nova_sha256_to_hex(digest, output));
}

int main(void)
{
    char hash[65];
    char invalid_hash[65] = { 0 };
    NovaSha256 context;
    uint8_t digest[32];

    nova_sha256_init(&context);
    assert(nova_sha256_final(&context, digest));
    assert(nova_sha256_to_hex(digest, hash));
    assert(strcmp(hash, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855") == 0);

    digest_chunks("abc", 1U, hash);
    assert(strcmp(hash, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad") == 0);

    digest_chunks("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq", 7U, hash);
    assert(strcmp(hash, "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1") == 0);

    assert(nova_sha256_from_hex(hash, digest));
    memcpy(invalid_hash, "not-a-hash", sizeof("not-a-hash"));
    assert(!nova_sha256_from_hex(invalid_hash, digest));
    assert(!nova_sha256_update(&context, "x", 1U)); /* finalized context */
    puts("NoVaCORE streaming SHA-256 tests: PASS");
    return 0;
}
