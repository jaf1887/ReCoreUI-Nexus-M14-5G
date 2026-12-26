// SPDX-License-Identifier: GPL-2.0-or-later
// Enumerate possible file:write sources including both conditional branches.
#include <stdio.h>
#include <sepol/policydb/policydb.h>

static policydb_t p;
static uint32_t file_class, write_bit, target;
static ebitmap_t writers;
static uint32_t explain;

static int collect(avtab_key_t *key, avtab_datum_t *data, void *unused)
{
    if (key->target_class != file_class || !(key->specified & AVTAB_ALLOWED) ||
        !(data->data & write_bit))
        return 0;
    if (!key->target_type || key->target_type > p.p_types.nprim ||
        !key->source_type || key->source_type > p.p_types.nprim)
        return -1;
    if (!ebitmap_get_bit(&p.type_attr_map[target-1], key->target_type-1))
        return 0;
    if (explain) {
        if (ebitmap_get_bit(&p.attr_type_map[key->source_type-1], explain-1))
            printf("%s %s file write\n", p.p_type_val_to_name[key->source_type-1],
                   p.p_type_val_to_name[key->target_type-1]);
        return 0;
    }
    return ebitmap_union(&writers, &p.attr_type_map[key->source_type-1]);
}

int main(int argc, char **argv)
{
    policy_file_t file;
    policy_file_init(&file);
    file.type = PF_USE_STDIO;
    if ((argc != 3 && argc != 4) || !(file.fp = fopen(argv[1], "rb")) ||
        policydb_init(&p) || policydb_read(&p, &file, 0))
        return 1;
    fclose(file.fp);
    class_datum_t *cl = hashtab_search(p.p_classes.table, "file");
    type_datum_t *type = hashtab_search(p.p_types.table, argv[2]);
    if (!cl || !type || type->flavor != TYPE_TYPE || !p.attr_type_map)
        return 1;
    if (argc == 4) {
        type_datum_t *source = hashtab_search(p.p_types.table, argv[3]);
        if (!source || source->flavor != TYPE_TYPE || !source->s.value)
            return 1;
        explain = source->s.value;
    }
    perm_datum_t *perm = hashtab_search(cl->permissions.table, "write");
    if (!perm && cl->comdatum)
        perm = hashtab_search(cl->comdatum->permissions.table, "write");
    if (!perm || !perm->s.value || perm->s.value > 32)
        return 1;
    file_class = cl->s.value;
    write_bit = 1U << (perm->s.value-1);
    target = type->s.value;
    ebitmap_init(&writers);
    if (avtab_map(&p.te_avtab, collect, NULL) || avtab_map(&p.te_cond_avtab, collect, NULL))
        return 1;
    ebitmap_node_t *node;
    unsigned int bit;
    ebitmap_for_each_positive_bit(&writers, node, bit)
        puts(p.p_type_val_to_name[bit]);
    ebitmap_destroy(&writers);
    policydb_destroy(&p);
    return fflush(stdout) || ferror(stdout);
}
