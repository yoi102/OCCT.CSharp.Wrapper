#include "MemoryStreams.hxx"
#include <iostream>
#include <stdexcept>

int main()
{
  try
  {
    OCCTBinding::NativeMemoryStream stream;
    OCCTBinding::StreamInputBytes bytes{std::string("\0\xff\xc0\x80\0x",6)};
    stream.Reset(bytes);
    if (stream.Length()!=6 || stream.GetBytes().bytes!=bytes.bytes) throw std::runtime_error("binary reset changed bytes");
    auto shared=stream.Share();
    if (&stream.Input()!=&shared.Input() || &stream.Output()!=&shared.Output()) throw std::runtime_error("Share cloned native cursors");
    if (stream.Read(2).bytes!=bytes.bytes.substr(0,2) || shared.TellRead()!=2 || stream.TellWrite()!=0)
      throw std::runtime_error("input/output cursor or shared state changed");
    stream.SeekWrite(5,OCCTBinding::MemoryStreamOrigin::Begin);
    stream.Write(OCCTBinding::StreamInputBytes{std::string("z")});
    if (shared.GetBytes().bytes!=bytes.bytes.substr(0,5)+"z") throw std::runtime_error("binary overwrite failed");
    shared.ClearState();shared.SeekRead(0,OCCTBinding::MemoryStreamOrigin::Begin);
    if (shared.Read(100).bytes.size()!=6 || !(stream.StateBits()&1) || !(stream.StateBits()&2))
      throw std::runtime_error("EOF/short read state was hidden");
    stream.ClearState();stream.SeekRead(0,OCCTBinding::MemoryStreamOrigin::Begin);
    try { stream.Read(-1);throw std::runtime_error("negative count accepted"); } catch (const std::out_of_range&) {}
    try { stream.SeekRead(0,static_cast<OCCTBinding::MemoryStreamOrigin>(9));throw std::runtime_error("invalid origin accepted"); } catch (const std::out_of_range&) {}
    OCCTBinding::NativeMemoryStream survivor;
    { OCCTBinding::NativeMemoryStream parent;parent.Reset(bytes);survivor=parent.Share(); }
    if (survivor.GetBytes().bytes!=bytes.bytes) throw std::runtime_error("Shared state died with another wrapper");
    std::cout << "native memory stream bytes, shares, cursors, state and bounds passed\n";
    return 0;
  }
  catch (const std::exception& error) { std::cerr << error.what() << '\n';return 1; }
}
