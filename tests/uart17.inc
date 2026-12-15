/* OASIS private phone fixture. Only open the existing opt-in marker for
 * read access. No diagnostic file creation, truncation, or appending. */
void i30_field_close(I30FieldDiag *diag)
{
    if (diag->file)
        CloseHandle(diag->file);
    diag->file = 0;
}

void i30_field_open(I30FieldDiag *diag)
{
    CE_HANDLE opt = CreateFileW(L"\\DiskA3\\i30-aa-diagnostics.opt", 0x80000000U,
                                FILE_SHARE_READ, 0, 3, 0, 0);
    if (!opt || opt == (CE_HANDLE)-1)
        return;
    diag->file = opt;
    i30_field_begin_samples(diag);
}

static void write_records(I30FieldDiag *diag, const char *records, uint32_t size)
{
    if (!diag->file || !size || size>1920U)
        return;
    CE_WCHAR line[EVENT_LINE_CAPACITY];
    unsigned n=0;
    for (unsigned i=0; i<size; ++i) {
        if (n>=EVENT_LINE_CAPACITY-1)
            return;
        line[n++]=(unsigned char)records[i];
        if (records[i]=='\n') {
            line[n]=0;
            OutputDebugStringW(line);
            n=0;
        }
    }
}
