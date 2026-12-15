// Compiles the engine's glue decompression (copied from engines/darkseed2/resources.cpp, only the file
// access lines changed to stdio) and writes the decoded glue file. Used by re/tools/emu_engine_glue.py.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint8_t byte; typedef uint16_t uint16; typedef uint32_t uint32; typedef int32_t int32;
#define READ_LE_UINT16(p) ((uint16)(((const byte *)(p))[0] | (((const byte *)(p))[1] << 8)))
#define READ_LE_UINT32(p) ((uint32)(((const byte *)(p))[0] | (((const byte *)(p))[1] << 8) | (((const byte *)(p))[2] << 16) | ((uint32)((const byte *)(p))[3] << 24)))

static uint32 uncompressGlueChunk(byte *outBuf, const byte *inBuf, int n) {
	int countRead    = 0;
	int countWritten = 0;

	uint16 mask;
	int32 offset;
	uint32 count;

	mask = 0xFF00 | *inBuf++;

	while (1) {
		if (mask & 1) {
			// Direct copy

			mask >>= 1;

			*outBuf++ = *inBuf++;
			*outBuf++ = *inBuf++;

			countWritten += 2;

		} else {
			// Copy from previous output

			mask >>= 1;

			count = READ_LE_UINT16(inBuf);
			inBuf += 2;

			offset = (count >> 4)  + 1;
			count  = (count & 0xF) + 3;

			for (int i = 0; i < 8; i++)
				outBuf[i] = outBuf[-offset + i];

			if (count > 8)
				for (int i = 0; i < 10; i++)
					outBuf[i + 8] = outBuf[-offset + 8 + i];

			outBuf += count;
			countWritten += count;
		}

		if ((mask & 0xFF00) == 0) {
			countRead += 17;
			if (countRead >= n)
				break;

			mask = 0xFF00 | *inBuf++;
		}
	}

	return countWritten;
}


static byte *uncompressGlue(FILE *_file, uint32 *outSize) {
	fseek(_file, 0, SEEK_SET);

	byte inBuf[2048];

	memset(inBuf, 0, 2048);

	int nRead = (int)fread(inBuf, 1, 2048, _file);

	if (nRead != 2048) { fprintf(stderr, "short\n"); return 0; }

	uint32 size = READ_LE_UINT32(inBuf + 2044) + 128;

	// Sanity check
	if (size >= (10*1024*1024)) { fprintf(stderr, "ENGINE ASSERT size %u >= 10 MB\n", size); return 0; }

	byte *outBuf = (byte *)malloc(size);

	memset(outBuf, 0, size);

	byte *oBuf = outBuf;
	while (nRead != 0) {
		uint32 toRead = 2040;
		uint32 written;

		if (nRead != 2048)
			// Round up to the next 17 byte block
			toRead = ((nRead + 16) / 17) * 17;

		// Decompress that chunk
		written = uncompressGlueChunk(oBuf, inBuf, toRead);

		oBuf += written;

		memset(inBuf, 0, 2048);
		nRead = (int)fread(inBuf, 1, 2048, _file);
	}

	*outSize = size;
	return outBuf;
}


int main(int argc, char **argv) {
	FILE *f = fopen(argv[1], "rb");
	if (!f) return 2;
	uint32 size = 0;
	byte *out = uncompressGlue(f, &size);
	if (!out) return 3;
	FILE *o = fopen(argv[2], "wb");
	fwrite(out, 1, size, o);
	fclose(o);
	printf("%u\n", size);
	return 0;
}
