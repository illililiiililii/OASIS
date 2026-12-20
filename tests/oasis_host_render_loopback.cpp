// Measure two test tones at the Windows render endpoint. Never record a microphone.
#include <windows.h>
#include <audioclient.h>
#include <endpointvolume.h>
#include <mmdeviceapi.h>

#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

template <class T> struct Release {
    void operator()(T *object) const { if (object) object->Release(); }
};
template <class T> using Com = std::unique_ptr<T, Release<T>>;

template<class T> Com<T> activate(IMMDevice *endpoint)
{
    T *object = nullptr;
    if (FAILED(endpoint->Activate(__uuidof(T), CLSCTX_ALL, nullptr, (void **)&object)))
        return nullptr;
    return Com<T>(object);
}

int run()
{
    IMMDeviceEnumerator *raw = nullptr;
    if (FAILED(CoCreateInstance(__uuidof(MMDeviceEnumerator), nullptr, CLSCTX_ALL,
                                __uuidof(IMMDeviceEnumerator), (void **)&raw)))
        return 2;
    Com<IMMDeviceEnumerator> enumerator(raw);
    IMMDevice *device = nullptr;
    if (FAILED(enumerator->GetDefaultAudioEndpoint(eRender, eMultimedia, &device)))
        return 3;
    Com<IMMDevice> endpoint(device);
    auto volume = activate<IAudioEndpointVolume>(device);
    BOOL muted = TRUE, muted_after = TRUE;
    float level = -1.0f, level_after = -1.0f;
    if (!volume || FAILED(volume->GetMute(&muted)) || FAILED(volume->GetMasterVolumeLevelScalar(&level))) {
        std::puts("Render endpoint controls unavailable. Playback skipped.");
        return 4;
    }
    if (muted || level <= 0.0f) {
        std::puts(muted ? "Render endpoint muted. Playback skipped." : "Render endpoint at zero. Playback skipped.");
        return 4;
    }
    auto stream = activate<IAudioClient>(device);
    WAVEFORMATEX *format = nullptr;
    if (!stream || FAILED(stream->GetMixFormat(&format)))
        return 5;
    std::unique_ptr<WAVEFORMATEX, decltype(&CoTaskMemFree)> format_memory(format, CoTaskMemFree);
    bool floating = format->wFormatTag == WAVE_FORMAT_IEEE_FLOAT;
    bool pcm = format->wFormatTag == WAVE_FORMAT_PCM;
    if (format->wFormatTag == WAVE_FORMAT_EXTENSIBLE && format->cbSize >= 22) {
        const auto *extended = reinterpret_cast<WAVEFORMATEXTENSIBLE *>(format);
        const GUID pcm_guid = {1, 0, 0x10, {0x80, 0, 0, 0xaa, 0, 0x38, 0x9b, 0x71}};
        GUID float_guid = pcm_guid;
        float_guid.Data1 = 3;
        floating = IsEqualGUID(extended->SubFormat, float_guid);
        pcm = IsEqualGUID(extended->SubFormat, pcm_guid);
    }
    if (!format->nChannels || !format->nSamplesPerSec ||
        !((floating && format->wBitsPerSample == 32) || (pcm && format->wBitsPerSample == 16)))
        return 6;
    if (FAILED(stream->Initialize(AUDCLNT_SHAREMODE_SHARED, AUDCLNT_STREAMFLAGS_LOOPBACK,
                                  0, 0, format, nullptr)))
        return 7;
    IAudioCaptureClient *capture = nullptr;
    if (FAILED(stream->GetService(__uuidof(IAudioCaptureClient), (void **)&capture)))
        return 8;
    Com<IAudioCaptureClient> capture_owner(capture);
    if (FAILED(stream->Start()))
        return 9;

    std::puts("READY");
    std::fflush(stdout);
    const auto start = GetTickCount64();
    const double radians = 6.283185307179586 / format->nSamplesPerSec;
#ifdef OASIS_CHAIN39_CAPTURE
    const double frequency[] = {400.0, 1200.0, 800.0};
#else
    const double frequency[] = {650.0, 1300.0, 1900.0};
#endif
    double peak[3] = {};
    double x[3] = {}, y[3] = {};
    UINT32 frames = 0;
    UINT64 total = 0;
    unsigned windows = 0, both = 0;
    while (GetTickCount64() - start < 2000U) {
        if (FAILED(capture->GetNextPacketSize(&frames))) return 10;
        while (frames) {
            BYTE *data = nullptr;
            DWORD flags = 0;
            if (FAILED(capture->GetBuffer(&data, &frames, &flags, nullptr, nullptr))) return 11;
            for (UINT32 i = 0; i < frames; ++i) {
                double sample = 0;
                if (!(flags & AUDCLNT_BUFFERFLAGS_SILENT)) {
                    const BYTE *p = data + i * format->nBlockAlign;
                    if (floating) {
                        float value;
                        std::memcpy(&value, p, sizeof(value));
                        sample = value;
                    } else {
                        short value;
                        std::memcpy(&value, p, sizeof(value));
                        sample = value / 32768.0;
                    }
                }
                for (unsigned k = 0; k < 3; ++k) {
                    x[k] += sample * std::cos(radians * frequency[k] * total);
                    y[k] += sample * std::sin(radians * frequency[k] * total);
                }
                ++total;
                const unsigned window = format->nSamplesPerSec / 50;
                if (total % window == 0) {
                    double a[3];
                    for (unsigned k = 0; k < 3; ++k) {
                        a[k] = 2.0 * std::hypot(x[k], y[k]) / window;
                        if (a[k] > peak[k]) peak[k] = a[k];
                        x[k] = y[k] = 0;
                    }
                    ++windows;
                    both += a[0] > 0.001 && a[1] > 0.004 && a[0] > 2 * a[2] && a[1] > 2 * a[2];
                }
            }
            if (FAILED(capture->ReleaseBuffer(frames))) return 12;
            if (FAILED(capture->GetNextPacketSize(&frames))) return 13;
        }
        Sleep(5);
    }
    if (FAILED(stream->Stop()) || FAILED(volume->GetMute(&muted_after)) ||
        FAILED(volume->GetMasterVolumeLevelScalar(&level_after)))
        return 14;
    std::printf("{\"capture_frames\":%llu,\"sample_rate\":%lu,\"windows_20ms\":%u,"
#ifdef OASIS_CHAIN39_CAPTURE
                "\"matching_windows\":%u,\"peak_400\":%.8f,\"peak_1200\":%.8f,"
                "\"peak_800\":%.8f,\"endpoint_settings_equal\":%s}\n",
#else
                "\"matching_windows\":%u,\"peak_650\":%.8f,\"peak_1300\":%.8f,"
                "\"peak_control_1900\":%.8f,\"endpoint_settings_equal\":%s}\n",
#endif
                (unsigned long long)total, (unsigned long)format->nSamplesPerSec, windows, both,
                peak[0], peak[1], peak[2], muted == muted_after && level == level_after ? "true" : "false");
    return 0;
}

int main()
{
    if (FAILED(CoInitializeEx(nullptr, COINIT_MULTITHREADED)))
        return 1;
    const int code = run();
    CoUninitialize();
    return code;
}
