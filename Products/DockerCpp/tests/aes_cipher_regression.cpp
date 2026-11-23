#include "esurfing/cipher.hpp"
#include <array>
#include <iostream>
#include <stdexcept>
using namespace esurfing;
int main(){
    unsigned checks=0;
    auto check=[&](bool ok){if(!ok)throw std::runtime_error("AES_REGRESSION_FAILED");++checks;};
    std::array<std::uint8_t,32> keys{};std::array<std::uint8_t,16> iv{};
    for(unsigned i=0;i<32;++i)keys[i]=i;
    for(unsigned i=0;i<16;++i)iv[i]=0xa0+i;
    Cipher c("11111111-1111-4111-8111-111111111111",keys,iv);
    // Independently generated with Node/OpenSSL AES-128-CBC, padding disabled.
    const std::string expected="A0A1A2A3A4A5A6A7A8A9AAABACADAEAFEDA330F90EECD16C003E5FB09BCFF3587D57D9CF24102C83566568C5ACB59B39";
    check(c.encrypt("test")==expected);check(c.decrypt(expected)=="test");check(c.uses_native_xml_profile());
    for(auto n:{1,15,16,17,31,32,33,255,4096,65536}){
        const std::string plain(n,'x');const auto encrypted=c.encrypt(plain);
        check(encrypted.size()==(32+(n+1+15)/16*16)*2);check(c.decrypt(encrypted)==plain);
    }
    const std::string utf8="\xe6\xb5\x8b\xe8\xaf\x95<&>";check(c.decrypt(c.encrypt(utf8))==utf8);
    for(auto n:{0,16,32,65585}){
        bool rejected=false;try{c.decrypt(std::string(n*2,'0'));}catch(const std::exception&){rejected=true;}check(rejected);
    }
    bool rejected=false;try{c.encrypt(std::string(65537,'x'));}catch(const std::exception&){rejected=true;}check(rejected);
    auto damaged=expected;damaged[40]=damaged[40]=='0'?'1':'0';rejected=false;
    try{c.decrypt(damaged);}catch(const std::exception&){rejected=true;}check(rejected);
    std::cout<<checks<<" double AES checks passed\n";
}
