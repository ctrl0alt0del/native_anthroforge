#pragma once
inline std::vector<MirrorRow> read_orbits(std::istream& in, int count, int shell, std::vector<int>& ends) {
    std::vector<MirrorRow> rows;
    for (int i=0;i<count;++i) {
        int size=0; in>>size;
        for (int k=0;k<size;++k) {
            MirrorRow row; in>>row.original>>row.partner;
            if(!in || row.original<0 || row.original>=shell || row.partner>=shell)
                throw std::runtime_error("Invalid mirror schedule row");
            rows.push_back(row);
        }
        ends.push_back(int(rows.size()));
    }
    return rows;
}
void Pipeline::initialize_mirrors() {
    const char* path=std::getenv("AF_STUDY_MIRROR_PLAN");
    if(!path) return;
    std::ifstream in(path); if(!in) throw std::runtime_error("Missing mirror plan");
    int count=0,shell=0; in>>mirror_mode;
    if(!in) throw std::runtime_error("Invalid mirror plan mode");
    if(!mirror_mode) return;
    in>>shell>>count;
    if(shell!=host.shell || count<1) throw std::runtime_error("Mirror schedule differs from seed");
    if(host.containment_project || host.sack.target_equality)
        throw std::runtime_error("Mirror trial requires the linear-bend skeletal profile");
    auto rows=read_orbits(in,count,shell,mirror_ends);
    mirror_rows.upload(rows);
}
void Pipeline::mirror_color(int group) {
    if(batches&&!batches->resident) throw std::runtime_error("Mirror trial needs resident contacts");
    update_containment(false,-1);
    if(!group && std::getenv("AF_STUDY_MIRROR_TRACE")) {
        trace_mirror_terms<<<blocks(size_t(mirror_ends.back())*32),128,0,stream>>>(f,mirror_rows.data,mirror_ends.back());
        finish_mirror_trace<<<1,1,0,stream>>>();
    }
    int first=mirror_ends[group], count=mirror_ends[group+1]-first;
    auto rows=mirror_rows.data+first;
    begin_phase("solve");
    propose_mirrors<<<blocks(size_t(count)*32),128,0,stream>>>(f,rows,count,mirror_mode);
    commit_mirrors<<<blocks(count),128,0,stream>>>(f,rows,count);
    end_phase(); dat_color();
}
