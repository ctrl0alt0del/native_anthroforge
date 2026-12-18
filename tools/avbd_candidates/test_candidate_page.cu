#include "candidate_page.cuh"
#include <cassert>

using namespace afcuda;
using namespace afcuda::fast;

struct Fixture {
    Memory memory;
    ContactPage page{memory};
    Buffer<Vec> points{memory};
    Buffer<Node> nodes{memory};
    Buffer<Query> queries{memory};
    Buffer<int> escape{memory};
    Buffer<State> result{memory};
    Buffer<Candidate> output{memory};
    Buffer<RadiusControl> radius{memory};
    Data f{};

    explicit Fixture(int count=1) {
        page.resize(1);
        escape.upload({1});
        queries.upload(std::vector<Query>(count,{0,-1,-1,0}));
        output.resize(count);
        result.resize(1);
        f.escape=escape.data;
        f.candidates=output.data;
        f.state=result.data;
        f.d.error=&result.data->error;
        f.d.shell=1;
        f.d.queries=queries.data;
        f.d.query_count=count;
        position(0,1);
    }

    void position(double point,double face,double r=.03) {
        points.upload({{point,0,0}});
        nodes.upload({{{face,0,0},{face,0,0},-1,-1,0,0}});
        radius.upload({RadiusControl{r}});
        f.d.old=points.data;
        f.d.nodes=nodes.data;
        f.d.radius=radius.data;
    }

    void expect(bool enabled,int visits,int candidates) {
        result.upload({State{}});
        auto before=memory.current;
        bool used=page.search(f,true,nullptr);
        assert(used==enabled);
        if(!used) candidate_queries<<<1,128>>>(f);
        auto value=result.download(1).front();
        assert(memory.current==before);
        assert(value.visits==visits && value.candidates==candidates && !value.error);
    }
};

void test_expiration() {
    Fixture case1;
    case1.position(0,.04);
    case1.expect(true,1,0);
    case1.expect(true,0,0);
    case1.position(.006,.034);
    case1.expect(true,1,1);
    case1.expect(true,1,1);
    case1.position(0,.02,.01);
    case1.expect(true,1,0);
    case1.position(0,.02,.02);
    case1.expect(true,1,1);
}

void test_page_handoff() {
    Fixture spill;
    spill.expect(true,1,0);
    spill.expect(true,0,0);
    check(cudaMemset(spill.page.records(),0x40,sizeof(ContactRecord)));
    assert(!spill.page.search(spill.f,false,nullptr));
    spill.position(0,.01);
    spill.expect(true,1,1);
    spill.f.d.node_stages=spill.escape.data;
    spill.expect(false,1,1);
}

int main() {
    constexpr int count=(sizeof(ContactRecord)-sizeof(ShellTravel)-sizeof(Vec))/sizeof(double);
    Fixture fits(count);
    fits.expect(true,count,0);
    Fixture tight(count+1);
    tight.position(0,.01);
    tight.expect(false,count+1,count+1);
    test_expiration();
    test_page_handoff();
}
