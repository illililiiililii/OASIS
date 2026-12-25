/* Offline interpreter only. Evaluate addresses before predicate suppression.
 * Never call mem_ea on an auto-increment operand: that schedules a write. */
static uint64_t counts80[7];
static uint64_t cycle80;
static uint32_t lines80[2], pc80[2];
static unsigned mask80, flags80;

static void load80(c6x_core *c, const c6x_insn *in)
{
    if (c->cycle != cycle80 || !counts80[0]) {
        cycle80 = c->cycle;
        mask80 = flags80 = 0;
    }
    const unsigned side = in->op[1].reg >= 32;
    const unsigned skip = in->cond_reg >= 0 &&
        ((c->reg[in->cond_reg] == 0) != in->cond_z);
    c6x_operand m = in->op[0];
    const unsigned post = (m.mem_mode & 10) == 10;
    m.mem_mode &= 5;
    lines80[side] = (post ? c->reg[m.reg] : mem_ea(c, &m)) >> 6;
    pc80[side] = in->addr;
    counts80[0]++;
    if (mask80 & (1u << side)) {
        counts80[6]++;
        mask80 = flags80 = 0;
    }
    mask80 |= 1u << side;
    flags80 |= skip << side;
    if (mask80 == 3) {
        counts80[1]++;
        if (flags80 == 1) {
            counts80[2]++;
            if (lines80[0] == lines80[1] && !counts80[3]++) {
                counts80[4] = pc80[0];
                counts80[5] = pc80[1];
            }
        }
    }
}

uint64_t oasis80_read(unsigned index)
{
    return index < 7 ? counts80[index] : 0;
}

void oasis80_reset(void)
{
    for (unsigned i=0; i<7; ++i) counts80[i] = 0;
}
