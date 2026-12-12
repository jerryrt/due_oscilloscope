#ifndef SOF_HZ_H
#define SOF_HZ_H
#include <stdint.h>

/*
 * The measured MCK: nominal, corrected by how far dev_us has moved from
 * the host's frames, which are 1 ms each.
 *
 * The difference is scaled and not dev_us itself. mck * dev_us passes
 * 2^64 after 57 h at 90 MHz, and a board up 15.9 days reported 9.8 MHz.
 * Scaled this way the limit is 6.5 years at USB's own 500 ppm.
 *
 * `frames` wraps at 49.7 days. dev_us is 64-bit and says which wrap it
 * is, because the two never differ by anything near half of one.
 */
static inline uint32_t sof_mck_hz(uint32_t mck_hz, uint32_t frames,
                                  uint64_t dev_us)
{
	uint64_t dev_ms = dev_us / 1000u;
	int32_t  ahead = (int32_t)(frames - (uint32_t)dev_ms);
	int64_t  ref_us = ((int64_t)dev_ms + ahead) * 1000;

	if (ref_us <= 0)
		return 0u;
	return (uint32_t)((int64_t)mck_hz +
	                  (int64_t)mck_hz * ((int64_t)dev_us - ref_us) / ref_us);
}

#endif /* SOF_HZ_H */
