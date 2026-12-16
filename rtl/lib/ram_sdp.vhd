-- RAM simple double port : 1 ecriture, 1 lecture synchrone.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity ram_sdp is
  generic (AW, DW : positive);
  port (clk : in std_logic; we : in std_logic; wa : in unsigned(AW-1 downto 0); wd : in std_logic_vector(DW-1 downto 0);
        ra : in unsigned(AW-1 downto 0); rd : out std_logic_vector(DW-1 downto 0));
end entity;
architecture rtl of ram_sdp is
  type mem_t is array (0 to 2**AW-1) of std_logic_vector(DW-1 downto 0);
  signal mem : mem_t;
begin
  process (clk) begin if rising_edge(clk) then
    if we = '1' then mem(to_integer(wa)) <= wd; end if;
    rd <= mem(to_integer(ra));
  end if; end process;
end architecture;
