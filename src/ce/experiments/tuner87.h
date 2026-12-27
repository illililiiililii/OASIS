static unsigned valid_radio(unsigned sample)
{
    const unsigned band = (sample >> 16) & 255U;
    const unsigned frequency = sample & 0xffffU;
    if ((band == 0x71 && frequency >= 500 && frequency <= 1800) ||
        ((band == 0x81 || band == 0x82) && frequency >= 8750 && frequency <= 10800))
        return sample & 0x3fffffffU;
    return 0;
}
